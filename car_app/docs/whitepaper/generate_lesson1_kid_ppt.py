#!/usr/bin/env python3
"""Lesson 1 PPT — sci-fi atmosphere, images blended not forced."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

SPACE = RGBColor(0x07, 0x0B, 0x14)
CARD = RGBColor(0x10, 0x18, 0x28)
CARD2 = RGBColor(0x14, 0x1F, 0x32)
CYAN = RGBColor(0x2E, 0xE6, 0xD6)
CYAN_DIM = RGBColor(0x1A, 0x9E, 0x96)
WHITE = RGBColor(0xE8, 0xF0, 0xF8)
MUTED = RGBColor(0x7A, 0x8E, 0xA4)
GLOW = RGBColor(0x0A, 0x3A, 0x48)
GRID = RGBColor(0x16, 0x24, 0x36)

W, H = Inches(13.333), Inches(7.5)
BLEND = Path(__file__).resolve().parent / "ppt_assets" / "blend"

ATM_HOLO = BLEND / "ppt_hologram_atm.png"
ATM_BRAIN = BLEND / "ppt_ai_brain_atm.png"
ATM_ROBOT = BLEND / "ppt_robot_atm.png"
MOTIF_ROBOT = BLEND / "ppt_robot_motif.png"
MOTIF_BRAIN = BLEND / "ppt_ai_brain_motif.png"
MOTIF_BOT = BLEND / "ppt_bot_friend_motif.png"
MOTIF_HOLO = BLEND / "ppt_hologram_motif.png"


def font(run, size=24, bold=False, color=WHITE):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = "Microsoft YaHei"


def base_space(slide):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
    sh.fill.solid()
    sh.fill.fore_color.rgb = SPACE
    sh.line.fill.background()
    # cyan hairline
    top = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Inches(0.06))
    top.fill.solid()
    top.fill.fore_color.rgb = CYAN
    top.line.fill.background()
    # soft orbs
    for l, t, s, c in [
        (Inches(11.0), Inches(-0.8), Inches(3.5), GLOW),
        (Inches(-1.2), Inches(5.5), Inches(3.0), RGBColor(0x14, 0x12, 0x28)),
    ]:
        orb = slide.shapes.add_shape(MSO_SHAPE.OVAL, l, t, s, s)
        orb.fill.solid()
        orb.fill.fore_color.rgb = c
        orb.line.fill.background()


def faint_grid(slide):
    for i in range(4):
        y = Inches(1.8 + i * 1.3)
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), y, Inches(12.1), Pt(0.5))
        line.fill.solid()
        line.fill.fore_color.rgb = GRID
        line.line.fill.background()


def add_pic(slide, path, l, t, w, h):
    if path.exists():
        slide.shapes.add_picture(str(path), l, t, width=w, height=h)


def veil(slide, strength="mid"):
    """Dark frosted veil so text stays readable over atmosphere."""
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
    sh.fill.solid()
    # can't do real alpha; approximate with near-space panels on text side later
    # Use a semi-covering left panel instead of full opaque wipe
    sh.line.fill.background()
    # Actually remove full veil — we use left glass panel instead
    # Delete approach: don't add full veil; caller adds glass_panel
    spTree = slide.shapes._spTree
    spTree.remove(sh._element)


def glass_panel(slide, l, t, w, h, fill=CARD, border=CYAN_DIM):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.color.rgb = border
    sh.line.width = Pt(1)
    try:
        sh.adjustments[0] = 0.08
    except Exception:
        pass
    return sh


def card(slide, l, t, w, h, fill=CARD, border=CYAN_DIM):
    return glass_panel(slide, l, t, w, h, fill=fill, border=border)


def t(slide, l, top, w, h, text, size=24, bold=False, color=WHITE, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(l, top, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    font(r, size=size, bold=bold, color=color)
    return box


def ts(slide, l, top, w, h, items, size=20, color=WHITE, gap=10):
    box = slide.shapes.add_textbox(l, top, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if i:
            p.space_before = Pt(gap)
        r = p.add_run()
        r.text = item
        font(r, size=size, color=color)
    return box


def chip(slide, l, top, w, h, text):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, top, w, h)
    sh.fill.solid()
    sh.fill.fore_color.rgb = CYAN
    sh.line.fill.background()
    try:
        sh.adjustments[0] = 0.3
    except Exception:
        pass
    t(slide, l, top + Inches(0.05), w, h - Inches(0.06), text, size=11, bold=True,
      color=SPACE, align=PP_ALIGN.CENTER)


def mark(slide):
    t(slide, Inches(10.4), Inches(0.2), Inches(2.6), Inches(0.3), "// AI CLASS", size=10, color=CYAN_DIM, align=PP_ALIGN.RIGHT)


def slide_clean(prs):
    """Most slides: design language only — calm sci-fi, no photo."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    base_space(s)
    faint_grid(s)
    mark(s)
    return s


def slide_atmosphere(prs, atm_path, motif=None, motif_box=None):
    """Hero slides: atmosphere image as environment, text on glass."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    base_space(s)
    # full-bleed atmosphere (pre-darkened)
    add_pic(s, atm_path, 0, 0, W, H)
    # left readability wash (gradient simulation via overlapping panels)
    wash = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(8.2), H)
    wash.fill.solid()
    wash.fill.fore_color.rgb = SPACE
    wash.line.fill.background()
    # soften edge of wash with a translucent-feeling middle strip (solid dark with cyan line)
    edge = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(7.6), 0, Inches(0.9), H)
    edge.fill.solid()
    edge.fill.fore_color.rgb = RGBColor(0x0A, 0x12, 0x1C)
    edge.line.fill.background()
    # cyan hairline
    top = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Inches(0.06))
    top.fill.solid()
    top.fill.fore_color.rgb = CYAN
    top.line.fill.background()
    if motif and motif_box:
        add_pic(s, motif, *motif_box)
    mark(s)
    return s


def slide_motif_corner(prs, motif, box):
    """Content slide with soft motif fading into far corner — not competing with text."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    base_space(s)
    faint_grid(s)
    add_pic(s, motif, *box)
    mark(s)
    return s


def build():
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H

    # 1 OPEN — atmosphere robot world, text in left field
    s = slide_atmosphere(prs, ATM_ROBOT)
    chip(s, Inches(0.85), Inches(1.6), Inches(2.3), Inches(0.36), "OPEN QUERY")
    t(s, Inches(0.85), Inches(2.4), Inches(6.5), Inches(2.4),
      "在场的小朋友——\n你们觉得，\n什么是天才？", size=34, bold=True)
    t(s, Inches(0.85), Inches(5.3), Inches(6.5), Inches(0.5),
      "想一想。大胆说——没有标准答案。", size=15, color=MUTED)

    # 2 cool thing — clean + tiny corner motif
    s = slide_motif_corner(prs, MOTIF_BOT, (Inches(10.2), Inches(4.6), Inches(2.8), Inches(2.8)))
    t(s, Inches(0.85), Inches(2.3), Inches(9.5), Inches(2.2),
      "今天，我要带大家\n做一件很酷的事。", size=36, bold=True)
    t(s, Inches(0.85), Inches(5.1), Inches(9.5), Inches(0.5),
      "做完它，你会更明白：天才，是怎么练出来的。", size=15, color=MUTED)

    # 3 choose — clean design, no photo
    s = slide_clean(prs)
    t(s, Inches(0.85), Inches(0.85), Inches(12), Inches(0.5), "选一个你真正想做的", size=28, bold=True)
    t(s, Inches(0.85), Inches(1.5), Inches(12), Inches(0.35), "跟着兴趣走。都可以。", size=15, color=MUTED)
    opts = ["游戏", "网站", "音乐 App", "教数学的 Agent", "教英语的 Agent", "你心里的那个…"]
    for i, o in enumerate(opts):
        col, row = i % 3, i // 3
        x = Inches(0.85 + col * 4.0)
        y = Inches(2.2 + row * 2.15)
        card(s, x, y, Inches(3.7), Inches(1.8))
        t(s, x, y + Inches(0.6), Inches(3.7), Inches(0.55), o, size=20, bold=True, align=PP_ALIGN.CENTER)

    # 4 look like — soft holo motif far right, text primary
    s = slide_motif_corner(prs, MOTIF_HOLO, (Inches(8.8), Inches(2.8), Inches(4.5), Inches(3.0)))
    chip(s, Inches(0.85), Inches(1.35), Inches(2.5), Inches(0.36), "BEFORE BUILD")
    t(s, Inches(0.85), Inches(2.2), Inches(7.5), Inches(2.5),
      "做之前——\n先想好：\n做成什么样子？", size=34, bold=True)
    t(s, Inches(0.85), Inches(5.3), Inches(7.5), Inches(0.7),
      "打开后，别人第一眼看到什么？\n像不像你心里的那个？", size=14, color=MUTED)

    # 5 features — clean
    s = slide_clean(prs)
    chip(s, Inches(0.85), Inches(1.5), Inches(2.5), Inches(0.36), "BEFORE BUILD")
    t(s, Inches(0.85), Inches(2.4), Inches(11), Inches(2.2),
      "那它应该有\n哪些功能？", size=38, bold=True)
    t(s, Inches(0.85), Inches(5.2), Inches(11), Inches(0.5),
      "先想最重要的一个，再想次要的。", size=15, color=MUTED)

    # 6 how — clean, quiet
    s = slide_clean(prs)
    t(s, Inches(0.85), Inches(2.5), Inches(11), Inches(2.0),
      "那……\n这些功能怎么实现？", size=38, bold=True)
    t(s, Inches(0.85), Inches(5.1), Inches(11), Inches(0.5),
      "不会写，也没关系——我们可以问。", size=15, color=MUTED)

    # 7 ask template — glass card, tiny bot whisper in corner
    s = slide_motif_corner(prs, MOTIF_BOT, (Inches(10.6), Inches(5.0), Inches(2.4), Inches(2.4)))
    t(s, Inches(0.85), Inches(0.75), Inches(12), Inches(0.5), "我不会做，但我可以这样问", size=26, bold=True)
    card(s, Inches(0.85), Inches(1.55), Inches(9.4), Inches(5.0), fill=CARD2, border=CYAN)
    ts(s, Inches(1.3), Inches(2.0), Inches(8.6), Inches(4.3), [
        "「我想做一个______，先做成什么样子？」",
        "「第一个功能只要______，怎么开始？」",
        "「现在出现______现象，下一步该改哪里？」",
        "「先不要全部做完，只帮我走通这一小步。」",
        "",
        "问一步 → 看懂 → 试一下 → 再问下一步。",
    ], size=18, gap=11)

    # 8 your turn — clean energy
    s = slide_clean(prs)
    t(s, Inches(0.85), Inches(2.4), Inches(11), Inches(2.2),
      "现在，轮到你们。\n问一步，做一步，看见一步。", size=34, bold=True)
    t(s, Inches(0.85), Inches(5.2), Inches(11), Inches(0.5),
      "卡住了就说出来——我们一起把下一句问漂亮。", size=15, color=MUTED)

    # 9 recap — clean list
    s = slide_clean(prs)
    t(s, Inches(0.85), Inches(0.7), Inches(12), Inches(0.45), "刚才，我们其实做了这些事", size=24, bold=True)
    steps = [
        "选了一个真正想做的东西",
        "想清楚：长什么样、有哪些功能",
        "不会做的时候，开始提问",
        "用工具，一步一步把功能问出来、做出来",
        "边做边试，直到它真的能打开 / 能用 / 能玩",
    ]
    for i, step in enumerate(steps):
        y = Inches(1.4 + i * 1.0)
        card(s, Inches(0.85), y, Inches(11.6), Inches(0.85))
        t(s, Inches(1.25), y + Inches(0.22), Inches(10.8), Inches(0.45), f"{i+1}   {step}", size=18, bold=True)

    # 10 cost — two panels, clean
    s = slide_clean(prs)
    t(s, Inches(0.85), Inches(0.7), Inches(12), Inches(0.45), "这款产品，原来要付多大的代价？", size=24, bold=True)
    card(s, Inches(0.85), Inches(1.45), Inches(5.6), Inches(5.1), border=MUTED)
    t(s, Inches(1.2), Inches(1.85), Inches(5.0), Inches(0.4), "过去", size=18, bold=True, color=MUTED)
    ts(s, Inches(1.2), Inches(2.55), Inches(5.0), Inches(3.5), [
        "学很久的技术",
        "请设计、开发、测试…",
        "花钱 · 花时间 · 等人协作",
        "很多人做不出第一版",
    ], size=17, gap=14, color=MUTED)
    card(s, Inches(6.85), Inches(1.45), Inches(5.6), Inches(5.1), fill=CARD2, border=CYAN)
    t(s, Inches(7.2), Inches(1.85), Inches(5.0), Inches(0.4), "现在", size=18, bold=True, color=CYAN)
    ts(s, Inches(7.2), Inches(2.55), Inches(5.0), Inches(3.5), [
        "想清楚要什么",
        "把问题问清楚",
        "说话就能推进产品",
        "一堂课就能看见雏形",
    ], size=17, gap=14)

    # 11 AI reveal — atmosphere brain (hero moment)
    s = slide_atmosphere(prs, ATM_BRAIN)
    chip(s, Inches(0.85), Inches(2.0), Inches(1.7), Inches(0.36), "SIGNAL")
    t(s, Inches(0.85), Inches(2.7), Inches(6.5), Inches(2.4),
      "让这一切发生的，\n是一种能力——\nAI。", size=34, bold=True, color=CYAN)

    # 12 what is AI — glass + soft brain motif
    s = slide_motif_corner(prs, MOTIF_BRAIN, (Inches(9.4), Inches(2.0), Inches(3.6), Inches(3.6)))
    t(s, Inches(0.85), Inches(0.85), Inches(8), Inches(0.5), "什么是 AI？", size=28, bold=True)
    card(s, Inches(0.85), Inches(1.7), Inches(8.0), Inches(4.6), fill=CARD2, border=CYAN)
    t(s, Inches(1.3), Inches(2.4), Inches(7.1), Inches(3.4),
      "AI 不是魔法盒子。\n\n它更像：一个读过很多知识、\n能陪你聊天、帮你拆问题、\n和你一起把事情做出来的搭档。", size=20, bold=True)

    # 13 why — clean list
    s = slide_clean(prs)
    t(s, Inches(0.85), Inches(0.75), Inches(12), Inches(0.5), "为什么要用 AI？", size=28, bold=True)
    reasons = [
        "因为难的事情，可以被拆开",
        "因为不会的技术，可以先问清楚再学着用",
        "因为想法不用等「长大以后」——现在就能试做出来",
        "因为你的时间，应该花在思考与创造，而不是卡住干等",
    ]
    for i, r in enumerate(reasons):
        y = Inches(1.55 + i * 1.2)
        card(s, Inches(0.85), y, Inches(11.6), Inches(1.0))
        t(s, Inches(1.3), y + Inches(0.28), Inches(10.8), Inches(0.5), r, size=18, bold=True)

    # 14 patient teacher — clean cards
    s = slide_clean(prs)
    t(s, Inches(0.85), Inches(0.7), Inches(12), Inches(0.5), "为什么 AI 像一位全能又有耐心的老师？", size=22, bold=True)
    items = [
        ("随时在", "夜里也能问，不怕麻烦别人"),
        ("很有耐心", "同一句话可以问很多遍"),
        ("很会拆题", "大问题能变成小步骤"),
        ("很全能", "做作品、学功课，都能陪练"),
    ]
    for i, (a, b) in enumerate(items):
        col, row = i % 2, i // 2
        x = Inches(0.85 + col * 6.1)
        y = Inches(1.6 + row * 2.5)
        card(s, x, y, Inches(5.8), Inches(2.2))
        t(s, x + Inches(0.4), y + Inches(0.5), Inches(5.0), Inches(0.45), a, size=22, bold=True, color=CYAN)
        t(s, x + Inches(0.4), y + Inches(1.2), Inches(5.0), Inches(0.5), b, size=15, color=MUTED)

    # 15 genius training — atmosphere again (second hero)
    s = slide_atmosphere(prs, ATM_BRAIN)
    t(s, Inches(0.85), Inches(1.9), Inches(6.8), Inches(3.2),
      "为什么 AI\n能把你们因材施教，\n练成「能解决问题的天才」？", size=28, bold=True)
    t(s, Inches(0.85), Inches(5.5), Inches(6.8), Inches(0.7),
      "因为它跟着你的节奏走：\n你卡在哪，就从哪陪你想下一步。", size=14, color=MUTED)

    # 16 learning — clean
    s = slide_clean(prs)
    t(s, Inches(0.85), Inches(2.0), Inches(11), Inches(2.8),
      "刚才那么难的产品都能问出来——\n\n那学习上的问题呢？", size=30, bold=True)
    t(s, Inches(0.85), Inches(5.3), Inches(11), Inches(0.5),
      "试着用同一套问法，去碰你现在最卡的一道题 / 一块知识点。", size=15, color=MUTED)

    # 17 live try — clean
    s = slide_clean(prs)
    chip(s, Inches(0.85), Inches(0.75), Inches(2.1), Inches(0.36), "LIVE TRY")
    t(s, Inches(0.85), Inches(1.35), Inches(12), Inches(0.45), "现在现场试一次", size=26, bold=True)
    steps2 = [
        "说出你学习里最卡的一件事",
        "想象：做成什么样子才算松动了？",
        "它的「功能」是什么？（读懂 / 列式 / 写出开头……）",
        "用刚才的问法，只问下一步——然后自己走一步",
    ]
    for i, step in enumerate(steps2):
        y = Inches(2.15 + i * 1.15)
        card(s, Inches(0.85), y, Inches(11.6), Inches(0.95))
        t(s, Inches(1.3), y + Inches(0.25), Inches(10.8), Inches(0.5), f"{i+1}   {step}", size=17, bold=True)

    # 18 two kinds — clean contrast
    s = slide_clean(prs)
    t(s, Inches(0.85), Inches(0.7), Inches(12), Inches(0.45), "以后，大概只会有两种人", size=24, bold=True)
    card(s, Inches(0.85), Inches(1.45), Inches(5.6), Inches(5.1), fill=CARD2, border=CYAN)
    t(s, Inches(1.25), Inches(2.1), Inches(4.9), Inches(1.0), "会思考\n会用 AI 解决问题", size=22, bold=True, color=CYAN)
    t(s, Inches(1.25), Inches(3.7), Inches(4.9), Inches(1.8), "一天进步一截\n一日千里", size=26, bold=True)
    card(s, Inches(6.85), Inches(1.45), Inches(5.6), Inches(5.1), border=MUTED)
    t(s, Inches(7.25), Inches(2.1), Inches(4.9), Inches(1.0), "不会用 AI\n只被动接受知识", size=22, bold=True, color=MUTED)
    t(s, Inches(7.25), Inches(3.7), Inches(4.9), Inches(1.8), "进度很慢\n越来越吃力", size=26, bold=True, color=MUTED)

    # 19 genius close — soft robot atmosphere
    s = slide_atmosphere(prs, ATM_ROBOT)
    t(s, Inches(0.85), Inches(2.0), Inches(6.8), Inches(3.0),
      "所以——\n天才，不只是「天生就会」。\n\n更是：会想、会问、会做。", size=28, bold=True)
    t(s, Inches(0.85), Inches(5.5), Inches(6.8), Inches(0.5),
      "今天你们已经用一个项目，证明了这件事的开头。", size=14, color=MUTED)

    # 20 end — quiet, tiny motif
    s = slide_motif_corner(prs, MOTIF_BOT, (Inches(10.4), Inches(4.8), Inches(2.6), Inches(2.6)))
    t(s, Inches(0.85), Inches(2.4), Inches(9), Inches(1.3), "下课。", size=44, bold=True, color=CYAN)
    t(s, Inches(0.85), Inches(4.2), Inches(9), Inches(1.1),
      "带走作品，带走提问方式。\n下一次卡住——从「下一步该问什么」开始。", size=16, color=MUTED)

    out = Path(__file__).resolve().parent / "Growth_OS_第1课_课堂互动版_孩子用_V1.pptx"
    prs.save(str(out))
    print(f"Saved: {out}")
    print(f"Slides: {len(prs.slides)}")


if __name__ == "__main__":
    build()

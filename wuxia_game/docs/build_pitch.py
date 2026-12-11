#!/usr/bin/env python3
"""Build the commercial pitch deck for 《凡骨》."""
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

OUT = Path(__file__).resolve().parent / "凡骨-商业演讲.pptx"

BG = RGBColor(0x12, 0x0E, 0x0C)
PANEL = RGBColor(0x1E, 0x17, 0x12)
GOLD = RGBColor(0xE8, 0xC4, 0x78)
CREAM = RGBColor(0xF4, 0xE6, 0xC8)
MUTED = RGBColor(0xB0, 0x9E, 0x86)
RED = RGBColor(0xC4, 0x45, 0x38)
LINE = RGBColor(0x5C, 0x42, 0x28)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "PingFang SC"


def east_asia(run, name=FONT):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("a:rFonts"))
    if rFonts is None:
        rFonts = etree.SubElement(rPr, qn("a:rFonts"))
    rFonts.set(qn("a:eastAsia"), name)
    rFonts.set("ascii", name)
    rFonts.set("hAnsi", name)


def fill_rgb(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def add_rect(slide, l, t, w, h, color):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, l, t, w, h)
    fill_rgb(sh, color)
    return sh


def add_round(slide, l, t, w, h, color):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    fill_rgb(sh, color)
    try:
        sh.adjustments[0] = 0.08
    except Exception:
        pass
    return sh


def tf_set(shape, text, size, color=CREAM, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = None
    try:
        shape.text_frame.paragraphs[0].alignment = align
    except Exception:
        pass
    tf.paragraphs[0].alignment = align
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    east_asia(run)
    return tf


def add_text(slide, l, t, w, h, text, size, color=CREAM, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(l, t, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    try:
        tf._txBody.bodyPr.set("anchor", "t" if anchor == MSO_ANCHOR.TOP else "ctr")
    except Exception:
        pass
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_after = Pt(0)
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    east_asia(run)
    return box


def add_lines(slide, l, t, w, h, lines, size=16, color=CREAM, spacing=8, bold=False):
    box = slide.shapes.add_textbox(l, t, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(spacing)
        p.level = 0
        run = p.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        east_asia(run)
    return box


def notes(slide, text):
    ns = slide.notes_slide
    ns.notes_text_frame.text = text
    for p in ns.notes_text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(14)
            east_asia(r)


def footer(slide, page, total):
    add_text(slide, Inches(0.55), Inches(7.12), Inches(8), Inches(0.28), "凡骨  ·  商业说明", 10, MUTED)
    add_text(
        slide,
        Inches(11.4),
        Inches(7.12),
        Inches(1.4),
        Inches(0.28),
        f"{page:02d}  /  {total:02d}",
        10,
        MUTED,
        align=PP_ALIGN.RIGHT,
    )


def gold_rule(slide, l, t, w=Inches(1.4)):
    add_rect(slide, l, t, w, Emu(90000), GOLD)


def new_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect(s, Inches(0), Inches(0), Inches(13.333), Inches(7.5), BG)
    add_rect(s, Inches(0), Inches(0), Emu(90000), Inches(7.5), GOLD)
    return s


def heading(slide, kicker, title):
    add_text(slide, Inches(0.7), Inches(0.32), Inches(11.5), Inches(0.32), kicker, 12, GOLD, True)
    add_text(slide, Inches(0.7), Inches(0.58), Inches(12), Inches(0.62), title, 28, CREAM, True)
    gold_rule(slide, Inches(0.7), Inches(1.22))


def card(slide, l, t, w, h, title, body, tag=None):
    add_round(slide, l, t, w, h, PANEL)
    add_rect(slide, l, t, Emu(70000), h, GOLD)
    if tag:
        add_text(slide, l + Inches(0.22), t + Inches(0.14), w - Inches(0.36), Inches(0.28), tag, 11, GOLD, True)
        add_text(slide, l + Inches(0.22), t + Inches(0.42), w - Inches(0.36), Inches(0.4), title, 18, CREAM, True)
        add_lines(slide, l + Inches(0.22), t + Inches(0.88), w - Inches(0.36), h - Inches(1.05), body, 13, MUTED, 6)
    else:
        add_text(slide, l + Inches(0.22), t + Inches(0.18), w - Inches(0.36), Inches(0.4), title, 16, GOLD, True)
        add_lines(slide, l + Inches(0.22), t + Inches(0.62), w - Inches(0.36), h - Inches(0.78), body, 13, MUTED, 5)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    total = 14

    # 1 cover
    s = new_slide(prs)
    add_rect(s, Inches(0), Inches(0), Inches(13.333), Inches(7.5), BG)
    add_rect(s, Inches(0), Inches(0), Inches(13.333), Emu(80000), GOLD)
    add_rect(s, Inches(0), Inches(7.42), Inches(13.333), Emu(80000), GOLD)
    add_text(s, Inches(0.9), Inches(1.55), Inches(11), Inches(0.36), "微信横屏小游戏  ·  原创武侠人生", 16, GOLD, True)
    add_text(s, Inches(0.9), Inches(2.05), Inches(12), Inches(1.2), "凡  骨", 72, CREAM, True)
    add_text(s, Inches(0.9), Inches(3.35), Inches(11), Inches(0.5), "一介凡人 · 一命江湖", 24, GOLD)
    add_text(
        s,
        Inches(0.9),
        Inches(4.15),
        Inches(11),
        Inches(0.9),
        "只选男女，出身天定。从抓周到动手，用这一世走到宗师。\n死了才是完。重伤还能熬。",
        18,
        MUTED,
    )
    add_text(s, Inches(0.9), Inches(6.55), Inches(8), Inches(0.35), "商业说明  ·  2026", 14, MUTED)
    notes(
        s,
        "开场停三秒看标题。先报项目名《凡骨》，再报一句定位：微信横屏、原创武侠、人生而不是选名侠。\n"
        "不要先讲技术，不要先讲画面。先把「一介凡人、一命江湖」立住。\n"
        "过渡：今天只讲三件事——机会、产品、怎么赚钱和怎么往下做。",
    )

    # 2 agenda
    s = new_slide(prs)
    heading(s, "01  议程", "今天只讲清楚三件事")
    items = [
        ("市场", "微信小游戏已进入存量深耕。武侠心智在，同质供给在收缩。"),
        ("产品", "《凡骨》不是无双，也不是菜单过一年。是可走、可打、会死的一世人生。"),
        ("生意", "通道在微信，变现在 IAA+IAP，付费买体验不买属性。"),
    ]
    for i, (k, v) in enumerate(items):
        y = Inches(1.6) + Inches(i * 1.55)
        add_round(s, Inches(0.7), y, Inches(11.9), Inches(1.35), PANEL)
        add_text(s, Inches(1.0), y + Inches(0.28), Inches(1.6), Inches(0.7), f"0{i+1}", 28, GOLD, True)
        add_text(s, Inches(2.7), y + Inches(0.28), Inches(8.8), Inches(0.4), k, 22, CREAM, True)
        add_text(s, Inches(2.7), y + Inches(0.72), Inches(8.8), Inches(0.45), v, 15, MUTED)
    footer(s, 2, total)
    notes(
        s,
        "这一页控制在四十秒。三件事对应后面的结构，让听众有预期。\n"
        "强调：今天不讲金庸角色，不讲无双连招片，讲的是「凡人这一世」。",
    )

    # 3 market
    s = new_slide(prs)
    heading(s, "02  机会", "通道够大，题材有空档")
    stats = [
        ("6.54 亿", "微信小游戏 MAU\n2026 年 5 月  ·  QuestMobile"),
        ("+32.7%", "同比增速\n熟人社交仍在长"),
        ("745 亿", "2026 小游戏市场测算\nDataEye  ·  同比超 22%"),
        ("收缩", "武侠 / 仙侠在投数量\n传统重度题材小幅回落"),
    ]
    for i, (n, d) in enumerate(stats):
        x = Inches(0.7) + Inches(i * 3.1)
        add_round(s, x, Inches(1.55), Inches(2.9), Inches(2.35), PANEL)
        add_text(s, x + Inches(0.18), Inches(1.75), Inches(2.55), Inches(0.7), n, 28, GOLD, True, PP_ALIGN.CENTER)
        add_text(s, x + Inches(0.18), Inches(2.55), Inches(2.55), Inches(1.1), d, 13, MUTED, align=PP_ALIGN.CENTER)
    add_lines(
        s,
        Inches(0.7),
        Inches(4.15),
        Inches(12),
        Inches(2.4),
        [
            "结论不是「再做一款武侠」。结论是：国民心智还在，跟风无双和菜单养成已经挤满。",
            "腾讯侧公开口径：小游戏进入中重度内容窗口；模拟经营等人生向玩法 IAP 增速显著（模拟经营近一年约 210%）。",
            "《凡骨》站的位置：武侠外壳 + 人生模拟骨架 + 真操作战斗。不是最红的赛道，是最空的交叉点。",
            "数据口径：QuestMobile《2026 手机游戏行业半年报告》；DataEye 研究院 2026 上半年买量观察；微信小游戏开发者大会公开信息。",
        ],
        15,
        MUTED,
        8,
    )
    footer(s, 3, total)
    notes(
        s,
        "数字只报三个：六点五四亿月活、市场还在长、武侠供给在缩。不要把 PPT 念成研报。\n"
        "关键句：心智在、供给缩，说明不是品类死了，是旧做法乏了。\n"
        "提到模拟经营增速，是为了给后面「人生」玩法找商业参照，不是说我们做经营游戏。",
    )

    # 4 gap
    s = new_slide(prs)
    heading(s, "03  缺口", "玩家要的是江湖，市场上给的是模板")
    cols = [
        ("现有供给", ["选名侠、穿名门", "无双割草、自动连招", "菜单点一下，过一年", "死了重开，伤了也重开", "金庸皮、换皮玩法"]),
        ("玩家真实欲望", ["我是谁家的孩子", "这一拳是我打的", "日子是走出来的", "伤了还能熬，死了才完", "自己的姓名、自己的武"]),
        ("《凡骨》回答", ["只选男女，出身天定", "拳脚肘膝，真位移", "院子里跑，说话会长岁", "重伤伤根基，不死不重开", "全原创 IP，灵感不等于角色"]),
    ]
    for i, (title, body) in enumerate(cols):
        x = Inches(0.7) + Inches(i * 4.1)
        add_round(s, x, Inches(1.55), Inches(3.85), Inches(5.1), PANEL)
        add_rect(s, x, Inches(1.55), Inches(3.85), Inches(0.58), GOLD if i == 2 else LINE)
        add_text(
            s,
            x + Inches(0.2),
            Inches(1.62),
            Inches(3.45),
            Inches(0.45),
            title,
            18,
            BG if i == 2 else CREAM,
            True,
        )
        add_lines(s, x + Inches(0.25), Inches(2.35), Inches(3.35), Inches(4.0), [f"·  {b}" for b in body], 16, CREAM, 12)
    footer(s, 4, total)
    notes(
        s,
        "这一页用对比讲。左边是听众都见过的；中间是他们不好意思承认的欲望；右边是我们的答案。\n"
        "点到「过一年」和「选张无忌」时可以停一下，现场一定有人会心。\n"
        "不要贬低同行太久，三句够，马上落到凡骨。",
    )

    # 5 product
    s = new_slide(prs)
    heading(s, "04  产品", "《凡骨》是什么")
    add_round(s, Inches(0.7), Inches(1.55), Inches(11.9), Inches(1.55), PANEL)
    add_text(
        s,
        Inches(0.95),
        Inches(1.75),
        Inches(11.4),
        Inches(1.15),
        "一款可走、可打、会死的 2D 武侠人生。\n玩家只决定性别，其余由出身与抓周落下，再用手脚把这一世走完。",
        20,
        CREAM,
    )
    defs = [
        ("平台", "微信小游戏\n横屏 16:9"),
        ("类型", "人生模拟\n+ 动作对打"),
        ("视角", "2D 可走场景\n素材与脚本分离"),
        ("IP", "全原创\n金庸只作气质参考"),
        ("寿命", "最长一百五十岁\n死了这一世结束"),
    ]
    for i, (k, v) in enumerate(defs):
        x = Inches(0.7) + Inches(i * 2.48)
        add_round(s, x, Inches(3.35), Inches(2.32), Inches(2.85), PANEL)
        add_text(s, x + Inches(0.15), Inches(3.55), Inches(2.02), Inches(0.4), k, 13, GOLD, True)
        add_text(s, x + Inches(0.15), Inches(4.05), Inches(2.02), Inches(1.8), v, 16, CREAM)
    footer(s, 5, total)
    notes(
        s,
        "把定义念慢。可走、可打、会死，三个字是产品钉。\n"
        "有人问是不是放置，答：不是。有人问是不是 MMO，答：不是，这一世是单人命运。\n"
        "横屏是为了打架和走院，不是为了 Pal 竖屏短视频。",
    )

    # 6 pillars
    s = new_slide(prs)
    heading(s, "05  方法", "四个不会让步的设计")
    cards = [
        ("命", "出身随机", ["农户、商贾、官宦、世家、宗门、隐世", "权重不同，农户最多，隐世最少", "门第决定起手，不决定结局"]),
        ("周", "抓周定向", ["桌上八到十件，家物至少一半", "宝宝爬过去拿，不是转盘抽奖", "锄头、算盘、官印、木剑、玉佩……"]),
        ("走", "日子用脚走", ["没有「过一年」按钮", "跑、说话、出门，才会长大", "七岁才能出村门"]),
        ("打", "这一拳是自己的", ["拳、脚、肘、膝四键分开", "肘膝贴身才有用，远了空摆", "体力耗尽，站不住"]),
    ]
    for i, (tag, title, body) in enumerate(cards):
        x = Inches(0.7) + Inches(i * 3.1)
        card(s, x, Inches(1.55), Inches(2.9), Inches(5.1), title, body, tag)
    footer(s, 6, total)
    notes(
        s,
        "四个字：命、周、走、打。可以让听众跟着记。\n"
        "抓周要讲清：不是抽卡，是周岁仪式，家物占比保证出身味道，其余是旁路机缘。\n"
        "战斗强调肘膝距离，这是演示时最好看懂的点。",
    )

    # 7 opening
    s = new_slide(prs)
    heading(s, "06  开局", "三分钟内，这一世已经不像别人")
    steps = [
        ("01", "选身", "只问男女。\n不问门派，不点资质。"),
        ("02", "认命", "出身随机揭晓。\n清河乡或云门沈氏，不是你点的。"),
        ("03", "抓周", "点桌上的物件。\n孩子爬过去，命运落下。"),
        ("04", "赐名", "沈白、柳絮……\n姓名是自己的，不是乔峰。"),
    ]
    for i, (n, t, b) in enumerate(steps):
        x = Inches(0.7) + Inches(i * 3.1)
        add_round(s, x, Inches(1.55), Inches(2.9), Inches(3.35), PANEL)
        add_text(s, x + Inches(0.2), Inches(1.75), Inches(2.5), Inches(0.45), n, 20, GOLD, True)
        add_text(s, x + Inches(0.2), Inches(2.25), Inches(2.5), Inches(0.45), t, 22, CREAM, True)
        add_text(s, x + Inches(0.2), Inches(2.85), Inches(2.5), Inches(1.6), b, 15, MUTED)
    add_round(s, Inches(0.7), Inches(5.1), Inches(11.9), Inches(1.5), PANEL)
    add_text(
        s,
        Inches(0.95),
        Inches(5.3),
        Inches(11.4),
        Inches(1.1),
        "出身权重：农户 28% · 商贾 22% · 官宦 16% · 世家 14% · 宗门 12% · 隐世 8%\n"
        "抓周桌上，本家物件不少于一半。剩下的是别人的路，也可能被你抓住。",
        16,
        CREAM,
    )
    footer(s, 7, total)
    notes(
        s,
        "演示可以从这一页切到真机：选男或女、等出身、点抓周。\n"
        "讲权重是为了让发行听懂「不是伪随机全是世家」。大多数人是泥里出来的，这才叫凡骨。",
    )

    # 8 childhood
    s = new_slide(prs)
    heading(s, "07  童年", "江湖从院子开始，不是从拜师开始")
    add_round(s, Inches(0.7), Inches(1.55), Inches(7.4), Inches(5.1), PANEL)
    add_lines(
        s,
        Inches(1.0),
        Inches(1.8),
        Inches(6.9),
        Inches(4.6),
        [
            "四岁起在院子里跑。娘在灶边，里巷孩童在门口。",
            "交谈、玩耍会让岁月往前走。满七岁，门栓才够得着。",
            "出门第一仗：里巷恶少。不是 Boss 演出，是被人拦路。",
            "这一段要解决的是：玩家相信「我是这个家里的孩子」。",
            "后面的宗门、偷学、自创武学，都建立在这口人味上。",
        ],
        17,
        CREAM,
        10,
    )
    card(
        s,
        Inches(8.35),
        Inches(1.55),
        Inches(4.25),
        Inches(5.1),
        "可玩切片已接通",
        [
            "选性别 → 出身 → 抓周",
            "院子移动 / 对话 / 出门",
            "第一场真位移对打",
            "横屏虚拟摇杆 + 四攻击键",
            "素材目录与逻辑解耦",
        ],
        "NOW",
    )
    footer(s, 8, total)
    notes(
        s,
        "强调童年不是过场动画。玩家要用摇杆跑，要去跟娘说话，要被小孩骂，才会想还手。\n"
        "「可玩切片已接通」是给商务的：不是概念，是能上手的。画面仍在打磨，玩法钉已经钉上。",
    )

    # 9 combat
    s = new_slide(prs)
    heading(s, "08  战斗", "四种打法，不是四个皮肤")
    moves = [
        ("拳", "中距", "快、稳、开门的手"),
        ("脚", "较远", "伤害更高，后摇更长"),
        ("肘", "贴身", "远了就是空摆"),
        ("膝", "贴身", "更疼，也更贪"),
    ]
    for i, (n, r, d) in enumerate(moves):
        x = Inches(0.7) + Inches(i * 3.1)
        add_round(s, x, Inches(1.55), Inches(2.9), Inches(2.5), PANEL)
        add_text(s, x + Inches(0.2), Inches(1.7), Inches(2.5), Inches(0.55), n, 28, GOLD, True)
        add_text(s, x + Inches(0.2), Inches(2.3), Inches(2.5), Inches(0.35), r, 14, RED, True)
        add_text(s, x + Inches(0.2), Inches(2.7), Inches(2.5), Inches(0.9), d, 15, MUTED)
    add_round(s, Inches(0.7), Inches(4.25), Inches(11.9), Inches(2.35), PANEL)
    add_lines(
        s,
        Inches(1.0),
        Inches(4.45),
        Inches(11.3),
        Inches(2.0),
        [
            "招式耗体力。耗尽不是扣血，是站不住——这是凡人，不是条血槽机器。",
            "武学（后续）再叠真气消耗。不会做成「点一下全屏特效」。",
            "演示口令：远了肘膝会空。听众自己上手十秒就能懂我们和自动战斗的差别。",
        ],
        16,
        CREAM,
        8,
    )
    footer(s, 9, total)
    notes(
        s,
        "能演示就演示。让对面自己按肘，打空，比讲设计文档有效。\n"
        "如果被问打击感：当前是手感骨架，特效和动画是下一阶段美术预算，不在今天装成成品。",
    )

    # 10 death
    s = new_slide(prs)
    heading(s, "09  规则", "伤得起，死不起")
    rules = [
        ("重伤", "可救。不因此把这一世抹掉。", "玩家敢上手，才敢长大。"),
        ("根基", "伤了会掉。命还在，路变窄。", "每一次逞强都记在身上。"),
        ("死亡", "这一世结束。不是扣次数。", "凡骨的重量在这里。"),
        ("一百五十岁", "天年上限。不是无限养成。", "时间是资源，不是挂机。"),
    ]
    for i, (t, a, b) in enumerate(rules):
        y = Inches(1.5) + Inches(i * 1.25)
        add_round(s, Inches(0.7), y, Inches(11.9), Inches(1.12), PANEL)
        add_text(s, Inches(1.0), y + Inches(0.32), Inches(2.2), Inches(0.5), t, 20, GOLD, True)
        add_text(s, Inches(3.4), y + Inches(0.18), Inches(5.4), Inches(0.75), a, 16, CREAM)
        add_text(s, Inches(8.9), y + Inches(0.32), Inches(3.4), Inches(0.5), b, 14, MUTED)
    footer(s, 10, total)
    notes(
        s,
        "有人会问：死了怎么留人？答：死的是这一世，不是账号。来世可以再走，但不是现在付费复活把死亡作废。\n"
        "商业化后面会讲：不卖「免死」。卖的是这一世走得更像自己。",
    )

    # 11 IP
    s = new_slide(prs)
    heading(s, "10  IP", "气质可以致敬，姓名必须是自己的")
    add_round(s, Inches(0.7), Inches(1.55), Inches(5.7), Inches(5.1), PANEL)
    add_text(s, Inches(0.95), Inches(1.8), Inches(5.2), Inches(0.4), "不做", 14, RED, True)
    add_lines(
        s,
        Inches(0.95),
        Inches(2.3),
        Inches(5.2),
        Inches(4.0),
        [
            "不以金庸人物为可选主角",
            "不以名著招式名为付费点",
            "不以「点击成为张无忌」获客",
            "不把版权风险写进投放素材",
        ],
        16,
        CREAM,
        10,
    )
    add_round(s, Inches(6.7), Inches(1.55), Inches(5.9), Inches(5.1), PANEL)
    add_text(s, Inches(6.95), Inches(1.8), Inches(5.4), Inches(0.4), "要做", 14, GOLD, True)
    add_lines(
        s,
        Inches(6.95),
        Inches(2.3),
        Inches(5.4),
        Inches(4.0),
        [
            "姓名、门派、地名全部原创",
            "龙影剑气可以有，人必须是凡人",
            "后期：偷学、融合、自创、邪功",
            "微信审核与长线运营都走得通",
        ],
        16,
        CREAM,
        10,
    )
    footer(s, 11, total)
    notes(
        s,
        "发行最怕的就是金庸皮。这一页主动把雷拆掉。\n"
        "可以说：我们吃的是武侠文化公约数，不是某本书的角色表。\n"
        "自创武学是长线内容引擎，也是 UGC 气质的伏笔，但今天不把饼画成社区产品。",
    )

    # 12 business
    s = new_slide(prs)
    heading(s, "11  生意", "买的是这一世的样子，不是这一世的数值")
    biz = [
        ("IAA", "触达与回访", "激励视频服务日常：看一看、走一走、回院子。不打断开局仪式，不打断关键对打。"),
        ("IAP 外观", "主力", "衣冠、兵器形、家园陈设、抓周主题。素材与脚本已分离，换皮不改逻辑。"),
        ("IAP 人生", "克制", "可卖「多走一世」的新开局，不卖免死、不卖根骨、不卖必中肘膝。"),
        ("社交", "微信原生", "这一世的抓周结果、第一场胜负、终局年龄，做成可转发的命途卡片。"),
    ]
    for i, (k, tag, v) in enumerate(biz):
        y = Inches(1.5) + Inches(i * 1.25)
        add_round(s, Inches(0.7), y, Inches(11.9), Inches(1.12), PANEL)
        add_text(s, Inches(1.0), y + Inches(0.32), Inches(2.0), Inches(0.5), k, 18, GOLD, True)
        add_text(s, Inches(3.1), y + Inches(0.32), Inches(2.0), Inches(0.5), tag, 14, RED, True)
        add_text(s, Inches(5.2), y + Inches(0.22), Inches(7.1), Inches(0.7), v, 15, CREAM)
    footer(s, 12, total)
    notes(
        s,
        "先讲原则：不买属性。这是给产品的，也是给审核和口碑的。\n"
        "外观能成立，是因为管线已经按「换 PNG 即可」搭好。这是生产成本优势。\n"
        "被问流水：现在不报空数字。先验证「愿不愿意为这一世付钱」，再谈量。\n"
        "可提微信首发 IAP 新游阶段性激励政策，作为通道红利，不是我们的收入承诺。",
    )

    # 13 roadmap
    s = new_slide(prs)
    heading(s, "12  阶段", "先把一生走通，再把江湖铺开")
    phases = [
        ("现在", "可玩切片", ["性别 / 出身 / 抓周", "院子与第一场对打", "伤、死、根基规则", "2D 资源清单已拆开"]),
        ("下一阶段", "一生骨架", ["经脉与真气", "宗门外门", "事件库把岁月填满", "武学偷学与融合雏形"]),
        ("上线形态", "微信一生", ["横屏正式包", "IAA+IAP 接通", "命途分享卡片", "一套可替换的国风素材"]),
        ("长线", "江湖生态", ["自创武学", "邪功与因果", "多世回响但不抹死", "PC 小游戏预留"]),
    ]
    for i, (k, t, body) in enumerate(phases):
        x = Inches(0.7) + Inches(i * 3.1)
        card(s, x, Inches(1.55), Inches(2.9), Inches(5.1), t, body, k)
    footer(s, 13, total)
    notes(
        s,
        "现在：诚实说是切片，不是成品。\n"
        "下一阶段才是「一生」，事件库比地图更重要。\n"
        "PC 小游戏只作为预留，因为真操作在键鼠和横屏上更舒服，但主战场仍是微信。",
    )

    # 14 close
    s = new_slide(prs)
    heading(s, "13  合作", "我们要什么，我们有什么")
    add_round(s, Inches(0.7), Inches(1.55), Inches(5.7), Inches(3.55), PANEL)
    add_text(s, Inches(0.95), Inches(1.75), Inches(5.2), Inches(0.4), "已有", 14, GOLD, True)
    add_lines(
        s,
        Inches(0.95),
        Inches(2.25),
        Inches(5.2),
        Inches(2.5),
        [
            "可演示的玩法闭环",
            "锁定的设计边界（不做什么）",
            "2D 换皮管线，适合共创美术",
            "微信横屏工程骨架",
        ],
        16,
        CREAM,
        8,
    )
    add_round(s, Inches(6.7), Inches(1.55), Inches(5.9), Inches(3.55), PANEL)
    add_text(s, Inches(6.95), Inches(1.75), Inches(5.4), Inches(0.4), "寻求", 14, GOLD, True)
    add_lines(
        s,
        Inches(6.95),
        Inches(2.25),
        Inches(5.4),
        Inches(2.5),
        [
            "发行与微信侧测试通道",
            "国风 2D 美术共创（场景 / 立绘）",
            "内容与数值的下一阶段制作资源",
            "不寻求把死亡规则改成付费复活",
        ],
        16,
        CREAM,
        8,
    )
    add_round(s, Inches(0.7), Inches(5.3), Inches(11.9), Inches(1.3), PANEL)
    add_text(
        s,
        Inches(0.95),
        Inches(5.55),
        Inches(11.4),
        Inches(0.85),
        "凡骨。不是选一个大侠来当。是把自己这一世，走到不能再走为止。",
        20,
        CREAM,
        True,
    )
    footer(s, 14, total)
    notes(
        s,
        "收束用最后那句，不要再加功能清单。\n"
        "Q&A 预备：画面？下一阶段共创。买量？先验证分享卡片。会不会做开放世界？不做。先把院子到宗门这一条命走厚。\n"
        "结束时把演示包打开，让人摸十秒肘膝。演讲停在手上，不要停在致谢页。",
    )

    prs.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()

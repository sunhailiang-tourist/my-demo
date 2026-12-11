#!/usr/bin/env python3
"""Generate Growth OS 4-lesson classroom PPT (dual-track intertwining)."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# ---- palette (classroom clear, not generic purple) ----
C_BG = RGBColor(0x0F, 0x1C, 0x2E)       # deep navy
C_PANEL = RGBColor(0x1A, 0x2F, 0x45)     # panel
C_ACCENT = RGBColor(0xE8, 0x6A, 0x33)    # warm orange
C_ACCENT2 = RGBColor(0x2A, 0x9D, 0x8F)   # teal
C_LINE_A = RGBColor(0xE8, 0x6A, 0x33)    # hobby line
C_LINE_B = RGBColor(0x2A, 0x9D, 0x8F)    # learning line
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_MUTED = RGBColor(0xA8, 0xB8, 0xC8)
C_CARD = RGBColor(0x24, 0x3B, 0x53)
C_WARN = RGBColor(0xF4, 0xA2, 0x61)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def set_run(run, size=18, bold=False, color=C_WHITE, font="Microsoft YaHei"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    # East Asian font
    rPr = run._r.get_or_add_rPr()
    from pptx.oxml.ns import qn
    # set asian font via latin fallback - YaHei works on most CN systems
    run.font.name = font


def add_bg(slide, color=C_BG):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    # send to back
    spTree = slide.shapes._spTree
    sp = shape._element
    spTree.remove(sp)
    spTree.insert(2, sp)


def add_rect(slide, l, t, w, h, fill=C_CARD, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1.5)
    try:
        shape.adjustments[0] = 0.08
    except Exception:
        pass
    return shape


def add_text(slide, l, t, w, h, text, size=18, bold=False, color=C_WHITE, align=PP_ALIGN.LEFT, font="Microsoft YaHei"):
    box = slide.shapes.add_textbox(l, t, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    set_run(run, size=size, bold=bold, color=color, font=font)
    return box


def add_para(tf, text, size=16, bold=False, color=C_WHITE, space_before=6, align=PP_ALIGN.LEFT):
    p = tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(space_before)
    run = p.add_run()
    run.text = text
    set_run(run, size=size, bold=bold, color=color)
    return p


def add_multiline(slide, l, t, w, h, lines, size=16, color=C_WHITE, bold_first=False):
    box = slide.shapes.add_textbox(l, t, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
            p.space_before = Pt(4)
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = line
        set_run(run, size=size, bold=(bold_first and i == 0), color=color)
    return box


def add_footer(slide, page, total, lesson_tag=""):
    label = f"Growth OS · 问通种子课  {lesson_tag}   {page}/{total}"
    add_text(slide, Inches(0.5), Inches(7.15), Inches(12), Inches(0.3), label, size=11, color=C_MUTED)


def add_bar(slide, color=C_ACCENT):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), SLIDE_H)
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()


def new_slide(prs):
    blank = prs.slide_layouts[6]
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    return slide


def title_slide(prs, title, subtitle, tag=""):
    slide = new_slide(prs)
    add_bar(slide, C_ACCENT)
    add_text(slide, Inches(0.8), Inches(2.2), Inches(11.5), Inches(1.2), title, size=36, bold=True, color=C_WHITE)
    add_text(slide, Inches(0.8), Inches(3.5), Inches(11.5), Inches(0.8), subtitle, size=18, color=C_MUTED)
    if tag:
        add_rect(slide, Inches(0.8), Inches(4.6), Inches(3.2), Inches(0.45), fill=C_ACCENT)
        add_text(slide, Inches(0.9), Inches(4.65), Inches(3), Inches(0.35), tag, size=14, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    return slide


def section_slide(prs, num, title, subtitle, accent=C_ACCENT):
    slide = new_slide(prs)
    add_bar(slide, accent)
    add_text(slide, Inches(0.8), Inches(2.4), Inches(11), Inches(0.5), num, size=18, color=accent, bold=True)
    add_text(slide, Inches(0.8), Inches(3.0), Inches(11.5), Inches(1), title, size=32, bold=True)
    add_text(slide, Inches(0.8), Inches(4.2), Inches(11.5), Inches(0.8), subtitle, size=16, color=C_MUTED)
    return slide


def content_slide(prs, title, bullets, tip=None, accent=C_ACCENT, footer_tag=""):
    slide = new_slide(prs)
    add_bar(slide, accent)
    add_text(slide, Inches(0.6), Inches(0.35), Inches(12), Inches(0.6), title, size=26, bold=True)
    add_rect(slide, Inches(0.6), Inches(1.1), Inches(12.1), Inches(5.5 if not tip else 4.5), fill=C_CARD)
    add_multiline(slide, Inches(0.9), Inches(1.3), Inches(11.5), Inches(5.0 if not tip else 4.1), bullets, size=17)
    if tip:
        add_rect(slide, Inches(0.6), Inches(5.8), Inches(12.1), Inches(1.0), fill=C_PANEL, line=accent)
        add_text(slide, Inches(0.85), Inches(5.95), Inches(11.6), Inches(0.7), "互动 · " + tip, size=15, bold=True, color=C_WARN)
    return slide


def two_col_slide(prs, title, left_title, left_lines, right_title, right_lines, tip=None, footer_tag=""):
    slide = new_slide(prs)
    add_bar(slide)
    add_text(slide, Inches(0.6), Inches(0.3), Inches(12), Inches(0.55), title, size=24, bold=True)

    add_rect(slide, Inches(0.5), Inches(1.0), Inches(5.9), Inches(4.6 if tip else 5.5), fill=C_CARD, line=C_LINE_A)
    add_text(slide, Inches(0.7), Inches(1.15), Inches(5.5), Inches(0.4), left_title, size=16, bold=True, color=C_LINE_A)
    add_multiline(slide, Inches(0.7), Inches(1.65), Inches(5.5), Inches(3.8), left_lines, size=15)

    add_rect(slide, Inches(6.9), Inches(1.0), Inches(5.9), Inches(4.6 if tip else 5.5), fill=C_CARD, line=C_LINE_B)
    add_text(slide, Inches(7.1), Inches(1.15), Inches(5.5), Inches(0.4), right_title, size=16, bold=True, color=C_LINE_B)
    add_multiline(slide, Inches(7.1), Inches(1.65), Inches(5.5), Inches(3.8), right_lines, size=15)

    if tip:
        add_rect(slide, Inches(0.5), Inches(5.85), Inches(12.3), Inches(0.95), fill=C_PANEL, line=C_ACCENT)
        add_text(slide, Inches(0.75), Inches(6.0), Inches(11.8), Inches(0.7), "互动 · " + tip, size=15, bold=True, color=C_WARN)
    return slide


def build():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    # ========== COVER ==========
    s = new_slide(prs)
    add_bar(s, C_ACCENT)
    add_text(s, Inches(0.8), Inches(1.6), Inches(11), Inches(0.4), "AI Native Growth OS", size=16, color=C_ACCENT, bold=True)
    add_text(s, Inches(0.8), Inches(2.2), Inches(11.5), Inches(1.2), "问通种子课 · 课堂演示文稿", size=36, bold=True)
    add_text(s, Inches(0.8), Inches(3.5), Inches(11.5), Inches(0.6), "四节独立结果课 × 双线缠绕（爱好共创 + 学困共诊）", size=18, color=C_MUTED)
    add_text(s, Inches(0.8), Inches(4.3), Inches(11.5), Inches(0.5), "对象：4 年级～初二　｜　单节 ≥90 分钟　｜　V0.1", size=15, color=C_MUTED)

    cards = [
        ("第1课", "喜欢的做成\n最难的拆开"),
        ("第2课", "游戏做成\n题型打通"),
        ("第3课", "工具可用\n关卡突破"),
        ("第4课", "作品过关\n学习过关"),
    ]
    for i, (a, b) in enumerate(cards):
        x = Inches(0.8 + i * 3.05)
        add_rect(s, x, Inches(5.2), Inches(2.85), Inches(1.4), fill=C_CARD)
        add_text(s, x + Inches(0.15), Inches(5.35), Inches(2.5), Inches(0.35), a, size=14, bold=True, color=C_ACCENT)
        add_text(s, x + Inches(0.15), Inches(5.75), Inches(2.5), Inches(0.7), b, size=14, color=C_WHITE)

    # ========== HOW TO USE ==========
    content_slide(
        prs,
        "如何使用本 PPT（给授课老师）",
        [
            "① 本 PPT 按「整课节奏」编排：封面总览 → 共用方法 → 四节完整流程 → 附录话术",
            "② 每节课内部顺序固定：预告 → 双线开诊 → 同源建模 → 共创 → 迁移 → 双验收 → 种子句",
            "③ 橙色条 = 线 A 爱好共创；青色条 = 线 B 学困共诊；两者必须同场缠绕，不可拆成两段课",
            "④ 标有「互动 ·」的页：停下让学生说话/写便签/演示，不要一路念稿",
            "⑤ AI 是陪练不是答案机：禁止「整包代做」算过关；老师只问「你卡在六步哪一步」",
            "⑥ 四节内容独立：可单上任意一节；连上则能力逐课加深",
        ],
        tip="开课前：准备便签两种颜色、双结果板、AI 协作环境账号、分层学困备用题",
    )

    # ========== OVERVIEW ==========
    section_slide(prs, "PART 0", "共用方法：问通闭环 + 双线缠绕", "四节课共用一套外壳，每节完整跑通一次")

    two_col_slide(
        prs,
        "双线缠绕：一节课里的两条线",
        "线 A · 爱好共创",
        [
            "问：你喜欢 / 想做什么？",
            "当场共创：网站 / 游戏 / 工具",
            "标准：能展示、能玩、能用",
            "过程：目标 → 拆 → 问 AI → 改 → 验",
            "",
            "目的：用惊喜结果建立「动手有效」",
        ],
        "线 B · 学困共诊",
        [
            "问：学习里最难 / 最烦的是什么？",
            "当场写清：目标 + 卡点",
            "标准：有思路卡 或 一小步真突破",
            "过程：与做作品同一套拆法",
            "",
            "目的：证明「同一双手」能打穿学习",
        ],
        tip="开诊结束必须有两张便签：左爱好 / 右学困。没有便签，不开工。",
    )

    content_slide(
        prs,
        "问通六步（每节都完整跑，不当「四节才教完」）",
        [
            "① 说清目标：我想做成什么？学习里我要攻破什么？",
            "② 说清卡点：卡在「想 / 拆 / 做 / 改」的哪一步？",
            "③ 拆成小问：大问题 → 一次只攻一个小问题",
            "④ 带着证据问 AI：我试过什么？现象 / 报错是什么？",
            "⑤ 先懂再改：AI 说了什么？我改哪一步？自己动手改",
            "⑥ 验一下：跑通 / 讲通 / 做对，才进入下一问",
            "",
            "种子句（每节收口）：只要我动手，问题就能解决。",
        ],
        tip="贴墙：把六步做成卡片；学生卡住时，只指向卡号，不代做。",
    )

    content_slide(
        prs,
        "每节课三件套验收（缺一不可）",
        [
            "【产出】可展示成品 + 学困突破记录（思路卡 / 真突破证据）",
            "【认知】孩子能自己说出种子句，不只是跟着读",
            "【能力闭环】当堂完整跑通：目标 → 卡点 → 提问 → 动手验证 → 过关",
            "",
            "颠覆传统：不是「讲概念→刷题」，而是 90 分钟内「双结果」落地",
            "老师三件事：问清楚 · 两线对齐 · 卡住闸门（没验证不许跳）",
        ],
    )

    # timeline shared
    content_slide(
        prs,
        "通用课堂节奏（90～100 分钟）",
        [
            "0–8′　　结果预告：今天双手结果是什么",
            "8–20′　　双线开诊：爱好便签 + 学困便签（必做）",
            "20–35′　 同源建模：两张纸，同一种拆法",
            "35–70′　 共创主战场：AI 陪练做作品，穿插回扣学困",
            "70–85′　 当场迁移：作品路径 → 学困三步 / 一小步突破",
            "85–95′　 双结果验收：互看 / 互玩 / 展示",
            "95–100′　认知钉子：种子句落地",
            "",
            "不可删：开诊 · 共创 · 迁移 · 双验收",
        ],
        tip="投影本页作「课堂导航」；每进入新段，回点一下进度。",
        accent=C_ACCENT2,
    )

    # ========== LESSON 1 ==========
    section_slide(prs, "第 1 课", "喜欢的，当场做成；最难的，当场拆开", "建立信念｜90–100 分钟｜独立成课", C_ACCENT)

    content_slide(
        prs,
        "第 1 课 · 今天的双结果（开场预告）",
        [
            "左手结果：做出「我的爱好主题页 / 互动页」——能打开展示",
            "右手结果：写清「学习里最大的难」——带走《学困三步卡》",
            "",
            "颠覆点：不用先学三个软件月；今天聊清楚，就能做成、能拆开",
            "种子句：只要我动手，问题就能解决。",
        ],
        tip="老师先演示一个成品主题页 30 秒，建立「一定会有结果」的预期。",
    )

    two_col_slide(
        prs,
        "第 1 课 · 双线开诊（8–20′）",
        "线 A · 问爱好",
        [
            "提问：",
            "「如果今天只能做一件酷的，你想做什么？」",
            "",
            "追问：",
            "· 是游戏、明星、运动、画画、还是别的？",
            "· 如果做成一页给你同学看，你最想写什么？",
            "",
            "产出：橙色便签《我要做的》",
        ],
        "线 B · 问学困",
        [
            "提问：",
            "「最近学习里，什么事一想到就头疼？」",
            "",
            "追问：",
            "· 是看不懂、不会做、还是时间来不及？",
            "· 难在第一步，还是做到一半卡住？",
            "",
            "产出：青色便签《我最难的》",
        ],
        tip="两人一组互问 3 分钟，再写便签；老师抽 2–3 人分享，示范如何挖到「卡点」而非空喊「数学难」。",
    )

    content_slide(
        prs,
        "第 1 课 · 同源建模（20–35′）",
        [
            "把两张便签放在一起，告诉孩子：",
            "",
            "爱好页怎么做：目标 → 分栏目 → 一节一节填 → 改到满意 → 打开看",
            "学困怎么攻：目标 → 拆成块 → 先攻一块 → 验证懂了 → 再下一块",
            "",
            "板书对照：",
            "　做成主题页的「栏目」　＝　学困的「小问题」",
            "　打开看一眼　　　　　＝　做完检查有没有真懂",
            "",
            "本段结束标准：每人写下——作品小目标 1 句 + 学困小目标 1 句",
        ],
        tip="请 1 位同学上台，老师带着把两句目标「对齐」成同结构，全班跟做。",
    )

    content_slide(
        prs,
        "第 1 课 · 共创主战场（35–70′）",
        [
            "任务：做出「我的爱好主题页」",
            "硬卡点 1（约 15′）：页面能打开，有标题 + 至少 2 个栏目",
            "硬卡点 2（约 15′）：有一句自我宣言 + 内容是自己的（不是空模板）",
            "",
            "AI 陪练规则：",
            "· 一次只问一个小问题（例如：「怎么加一个关于我的栏目？」）",
            "· 禁止：「帮我把整个网页全部写好」",
            "· 每改一次，必须自己刷新看结果",
            "",
            "巡场回扣（每 10 分钟喊一次）：",
            "「你做栏目时拆的方法，能不能用在你便签上那道难？」",
        ],
        tip="设「举手规则」：卡住先说「我卡在六步第几步」，再说现象；老师不直接代做。",
        accent=C_LINE_A,
    )

    two_col_slide(
        prs,
        "第 1 课 · 当场迁移（70–85′）",
        "作品侧",
        [
            "两人互看页面：",
            "· 我最喜欢你哪一栏？",
            "· 哪一句最像你本人？",
            "",
            "作者用 20 秒说：",
            "「我问了 AI 什么 → 我改了什么」",
        ],
        "学困侧 · 《学困三步卡》",
        [
            "对照做页面的路径填写：",
            "① 目标：我要攻破什么？",
            "② 卡点：卡在哪一步？",
            "③ 明天第一步：最小可做的一步是什么？",
            "",
            "过关：三步写清，能讲给同桌听",
        ],
        tip="抽 2 人完整演示「作品路径 → 三步卡」；全班对照修改自己的卡。",
    )

    content_slide(
        prs,
        "第 1 课 · 双结果验收 + 种子句（85–100′）",
        [
            "验收清单：",
            "□ 爱好页能打开、能展示",
            "□ 《学困三步卡》填完且同桌听得懂",
            "□ 至少两轮「提问 → 改 → 见效果」",
            "",
            "认知钉子（请孩子自己说，不要只齐读）：",
            "「我想做的，动手就能成真；最难的，也能先拆开。」",
            "",
            "种子句（可齐声 + 写在卡上）：",
            "只要我动手，问题就能解决。",
        ],
        tip="可选：拍照上传「作品 + 三步卡」到班级墙，形成第一周成果资产。",
        accent=C_ACCENT2,
    )

    # ========== LESSON 2 ==========
    section_slide(prs, "第 2 课", "很难的游戏做成了；很难的题也能这样打", "加深拆难与验证｜独立成课", C_ACCENT)

    content_slide(
        prs,
        "第 2 课 · 今天的双结果（开场预告）",
        [
            "左手结果：做出「能当场玩」的完整小游戏（能动 / 能判定 / 有输赢）",
            "右手结果：《题型拆解卡》——把自己最慌的题型拆成 3 个小问",
            "（进阶：当场攻破其中 1 小问）",
            "",
            "颠覆点：传统编程几周才有可玩游戏；今天互玩你做的游戏",
            "种子句：很难的东西，动手拆着做，就能过。",
        ],
        tip="开场 60 秒：展示一个极简学生游戏，问「它看起来难，其实拆成几步？」",
    )

    two_col_slide(
        prs,
        "第 2 课 · 双线开诊（8–20′）",
        "线 A · 定游戏",
        [
            "提问：",
            "「你最想玩什么样的小游戏？」",
            "角色 / 规则 / 怎么算赢——你定",
            "",
            "落到三小问框架：",
            "① 角色怎么动？",
            "② 碰到怎样算？",
            "③ 怎样算赢 / 输？",
            "",
            "便签：我的三小问",
        ],
        "线 B · 定题型慌点",
        [
            "提问：",
            "「哪一类题你一见就慌？」",
            "应用题 / 阅读 / 英语写 / 计算……",
            "",
            "追问：",
            "慌在读题？列式？还是写到一半？",
            "",
            "便签：我的慌 + 卡在哪一步",
        ],
        tip="示范把「应用题慌」拆成：读懂问什么 → 找等量 → 列式。对照游戏三小问。",
    )

    content_slide(
        prs,
        "第 2 课 · 同源建模：游戏三问 = 题目三问（20–35′）",
        [
            "对照板：",
            "",
            "游戏：怎么动？　　　　题目：第一步该做什么？",
            "游戏：碰到怎样？　　　题目：关键信息 / 条件是什么？",
            "游戏：怎样算赢？　　　题目：怎样算做对 / 写完？",
            "",
            "关键认知：很难 ≠ 我不行；很难 = 还没拆开、还没跑起来",
            "",
            "本段结束：每人游戏三小问写清 + 题型三小问写清",
        ],
        tip="全班共创一个「公共迷你游戏目标」演示拆法 5 分钟，再回自己的题目。",
    )

    content_slide(
        prs,
        "第 2 课 · 共创主战场：做可玩游戏（35–70′）",
        [
            "硬卡点 1：角色能按你的方式动起来",
            "硬卡点 2：有胜负 / 得分 / 结束条件，同学能玩一轮",
            "",
            "验证铁律：每问 AI 一次 → 必须运行一次 → 看见结果再问下一问",
            "打回话术：若学生说「帮我把游戏全写好」→「先告诉我：你卡在动、碰、赢哪一个？」",
            "",
            "穿插回扣：",
            "「你刚为了让角色动起来问了什么？你的题型第一步，能不能也问得这么具体？」",
        ],
        tip="中场 3 分钟「炸弹抽查」：随机请人演示运行；演示不出则回硬卡点 1。",
        accent=C_LINE_A,
    )

    two_col_slide(
        prs,
        "第 2 课 · 当场迁移 + 互玩（70–85′）",
        "作品侧 · 互玩",
        [
            "规则：",
            "每人找两位同学玩自己的游戏",
            "玩的人说 1 句：最好玩的点",
            "做的人说 1 句：我卡最久的是哪步",
            "",
            "这是成就感峰值，务必留足时间",
        ],
        "学困侧 · 题型拆解卡",
        [
            "填写：",
            "① 题型名称",
            "② 三小问（对齐动/碰/赢）",
            "③ 我先打哪一问？",
            "",
            "进阶：当场做完「第一小问」真练习",
            "基础：能讲清先打哪一问即过关",
        ],
        tip="请「游戏做得好」且「拆题讲得清」的同学做 1 分钟榜样连接。",
    )

    content_slide(
        prs,
        "第 2 课 · 双结果验收 + 种子句",
        [
            "□ 游戏可玩（有人真玩过）",
            "□ 《题型拆解卡》完整",
            "□ 作品侧 ≥3 次运行验证",
            "",
            "认知钉子：很难不是我不行，是还没拆开、还没动手跑。",
            "种子句：很难的东西，动手拆着做，就能过。",
        ],
        accent=C_ACCENT2,
    )

    # ========== LESSON 3 ==========
    section_slide(prs, "第 3 课", "做一个别人能用的；攻一个自己过不去的", "加深质量与理解｜独立成课", C_ACCENT2)

    content_slide(
        prs,
        "第 3 课 · 今天的双结果（开场预告）",
        [
            "左手结果：做一个「别人真能用」的小工具（计时 / 抽签 / 错题卡 / 图鉴……）",
            "右手结果：《最小突破卡》——把自己长期过不去的关，压成最小一步",
            "",
            "颠覆点：交的不是作业本，是同学试用过的产品",
            "种子句：能做成别人能用的东西，就能攻下自己过不去的关。",
        ],
        tip="展示一个「最小可用」工具：只有一个按钮也能算产品。反对功能贪多。",
    )

    two_col_slide(
        prs,
        "第 3 课 · 双线开诊（8–20′）",
        "线 A · 定工具",
        [
            "提问：",
            "「你想做一个什么工具，帮到自己或同学？」",
            "",
            "约束：只做一个核心功能",
            "验收：别人不用你讲解，也能点会",
            "",
            "便签：工具名 + 核心功能一句",
        ],
        "线 B · 定过不去的关",
        [
            "提问：",
            "「哪个关卡你一直过不去？」",
            "背单词 / 作文开头 / 粗心 / 听不懂课……",
            "",
            "追问：",
            "如果只能进步一点点，最小的成功长什么样？",
            "",
            "便签：关卡名 + 最小成功标准",
        ],
        tip="强调「最小」：工具一个功能、学困一步突破。贪多是本课第一大敌。",
    )

    content_slide(
        prs,
        "第 3 课 · 同源建模：最小可用（20–35′）",
        [
            "产品语言 → 学习语言：",
            "",
            "最小可用功能（MVP）　＝　最小可用学习突破",
            "别人能点会　　　　　＝　自己能讲清 / 能做对一小步",
            "根据试用反馈改一版　＝　根据对错调整下一步",
            "",
            "本课能力重点（六步中的 ⑤⑥）：",
            "先懂再改 · 验了才算过 · 禁止复制完就交",
        ],
        tip="举例：作文最难过 → 最小突破不是「写完一篇」，而是「写出开头 3 句并自己读通」。",
    )

    content_slide(
        prs,
        "第 3 课 · 共创主战场（35–70′）",
        [
            "硬卡点 1：核心功能自己测通",
            "硬卡点 2：同学试用成功 + 收集 1 条真实反馈 + 改一版",
            "",
            "AI 提问模板（投影）：",
            "「我想做______功能。现在现象是______。我试过______。",
            "　请只提示下一步，不要一次给完整项目。」",
            "",
            "回扣学困：",
            "「你刚为了让别人能用，把功能收小了——你的学习关卡，最小突破是什么？」",
        ],
        tip="组织「试用市场」8 分钟：半班做东，半班试用，轮换。老师只记录谁在要整包答案。",
        accent=C_LINE_A,
    )

    two_col_slide(
        prs,
        "第 3 课 · 当场迁移（70–85′）",
        "作品侧",
        [
            "每人说清三句话：",
            "1. 我的核心功能是…",
            "2. 同学反馈是…",
            "3. 我改了…",
        ],
        "学困侧 · 《最小突破卡》",
        [
            "① 目标（过不去的关）",
            "② 最小一步（今天就能做）",
            "③ 验证方式（怎样算突破）",
            "",
            "当堂尽量走完最小一步",
            "至少：验证方式写清并能执行",
        ],
        tip="降维打击金句请学生自己填空：「我刚做成了____，所以____也没理由停着。」",
    )

    content_slide(
        prs,
        "第 3 课 · 双结果验收 + 种子句",
        [
            "□ 工具别人能用（有试用记录）",
            "□ 《最小突破卡》可执行",
            "□ 体现「先懂再改」至少一轮",
            "",
            "认知钉子：这么难的工具我都能做完，学习关卡更没理由停在原地。",
            "种子句：能做成别人能用的东西，就能攻下自己过不去的关。",
        ],
        accent=C_ACCENT2,
    )

    # ========== LESSON 4 ==========
    section_slide(prs, "第 4 课", "同一双手：作品过关，学习也过关", "加深跨场景自主｜独立成课", C_ACCENT)

    content_slide(
        prs,
        "第 4 课 · 今天的双结果（开场预告）",
        [
            "左手结果：完整作品 Demo（站 / 游戏 / 工具任选，能讲清过程）",
            "右手结果：《解难成功卡》——当场攻克今天最想干掉的学习难题（有证据）",
            "",
            "颠覆点：素质成果与学科学困同场过关，证明是同一套路",
            "种子句：只要我动手，爱好能解决，学习也能解决。",
        ],
        tip="教室前端贴「双结果板」，下课必须左右都填满。",
    )

    two_col_slide(
        prs,
        "第 4 课 · 双线开诊（8–20′）",
        "线 A · 收官作品",
        [
            "提问：",
            "「今天你要展示的作品是什么？」",
            "（新做或升配均可，当堂必须完整）",
            "",
            "说清：目标 / 别人看完能感受到什么",
            "",
            "便签：Demo 主题一句",
        ],
        "线 B · 今日必杀学困",
        [
            "提问：",
            "「今天你最想干掉的学习难题是哪一道 / 哪一类？」",
            "",
            "约束：必须具体，不能只说「数学不好」",
            "",
            "便签：难题 + 怎样算干掉",
        ],
        tip="本课少讲多做：开诊后尽快进入自主闭环，老师变「急诊点拨」。",
    )

    content_slide(
        prs,
        "第 4 课 · 同源建模：自主过关清单（20–30′，缩短讲）",
        [
            "今天你要无提示跑通六步（作品 + 学困各一遍）：",
            "",
            "① 目标　② 卡点　③ 小问　④ 带证据问　⑤ 懂了再改　⑥ 验证",
            "",
            "展示句式（Demo Day 必说）：",
            "「我做作品时用了第×步解决______；",
            "　打学习难题时，我用了同一套第×步解决______。」",
            "",
            "证据要求：截图 / 写下的步骤 / 做对的小问 —— 三选一以上",
        ],
        tip="发《解难成功卡》纸质版，边做边填，避免最后补回忆。",
    )

    content_slide(
        prs,
        "第 4 课 · 共创与攻关并行（30–70′）",
        [
            "时间块建议：",
            "30–50′　作品收官（必须能演示）",
            "50–70′　学困攻坚（必须有证据）",
            "",
            "老师巡场只说三句之一：",
            "1. 「你卡在六步第几步？」",
            "2. 「你试过什么？现象是什么？」",
            "3. 「作品这条和学困这条，哪条还没验证？」",
            "",
            "红线：AI 整包代做、抄答案无过程 —— 不得进入 Demo Day",
        ],
        tip="设「双灯」：作品绿灯 + 学困绿灯都亮，才能排队展示。",
        accent=C_LINE_A,
    )

    content_slide(
        prs,
        "第 4 课 · Demo Day + 迁移叙事（70–90′）",
        [
            "每人/每组 1～2 分钟：",
            "① 展示作品（30 秒）",
            "② 展示学困证据（30 秒）",
            "③ 说出连接句：同一双手、同一步骤",
            "",
            "同伴反馈只准两句：",
            "「我看到你动手的证据是……」",
            "「我学到你可以这样问……」",
            "",
            "禁止空洞夸赞：「你好棒」——必须落到过程。",
        ],
        tip="请 1 位「起点最弱但双过关」的同学压轴，强化信念而非天才叙事。",
    )

    content_slide(
        prs,
        "第 4 课 · 终章验收 + 种子句（90–100′）",
        [
            "□ 作品可展示且讲清过程",
            "□ 《解难成功卡》含证据",
            "□ 能独立复述自己的问通路径",
            "",
            "认知钉子：爱好和学习，是同一双手、同一套路。",
            "种子句：只要我动手，爱好能解决，学习也能解决。",
            "",
            "结营一句（可选）：",
            "从今天起，遇到难事先动手拆，再问，再验——而不是先放弃。",
        ],
        accent=C_ACCENT2,
    )

    # ========== APPENDIX ==========
    section_slide(prs, "APPENDIX", "附录：话术 · 检查表 · 应急", "授课现场可直接翻到使用", C_MUTED)

    content_slide(
        prs,
        "附录 A · 高频引导话术（直接说）",
        [
            "「你自己选：今天作品主题跟谁的爱好走？」",
            "「学习里这件事，难在看不懂，还是不知道第一步？」",
            "「你做游戏时第一个小问是什么？那这道题的第一个小问是什么？」",
            "「AI 说了一大段，你听懂了哪一句？那就只改那一句。」",
            "「先别要答案——你试过什么？现象是什么？」",
            "「没跑通，就不算过关。我们一起看卡在六步哪一步。」",
            "「两张便签用同一种拆法——看，它们本来就是一条路。」",
        ],
        tip="把本页打印成讲师手卡，夹在胸卡后。",
    )

    content_slide(
        prs,
        "附录 B · 双结果板（教室前端抄写）",
        [
            "【今天的双结果】",
            "",
            "左：我做成的 ______________________（作品名）",
            "",
            "右：我拆开 / 突破的 ________________（学困名）",
            "",
            "中间共用路径：",
            "目标 → 卡点 → 小问 → 提问 → 动手 → 验证",
            "",
            "种子句：只要我动手，问题就能解决。",
        ],
    )

    two_col_slide(
        prs,
        "附录 C · 分档（4 年级～初二同班）",
        "基础档 · 保底结果",
        [
            "作品：模板脚手架 + 改内容与关键交互",
            "学困：写出三步思路即过关",
            "AI：允许更多提示模板",
            "",
            "原则：人人下课有成品",
        ],
        "进阶档 · 加码结果",
        [
            "作品：自定玩法 / 功能 + 多一轮迭代",
            "学困：当场完成一小步真练习",
            "AI：提示更短，逼自己说清",
            "",
            "原则：吃得饱也不拖累全班",
        ],
        tip="同一教室两种便签标记档位，避免用「你行/你不行」标签学生。",
    )

    content_slide(
        prs,
        "附录 D · 课时应急（超时 / 卡死 / 失控）",
        [
            "超时：优先保「开诊 + 共创硬卡点 1 + 迁移三步卡 + 种子句」；互玩可缩短",
            "作品卡死：切换脚手架模板，30 分钟内仍要可展示",
            "学困空泛：给备用分层题（应用题建模 / 阅读找论点 / 英语造句）逼具体",
            "有人抄答案：公开规则重申——无过程不算过关，重做最小一步验证",
            "过静：启动「同桌 60 秒互问」破冰",
            "过闹：进入「炸弹抽查运行」收注意力",
        ],
    )

    content_slide(
        prs,
        "附录 E · 四节能力加深一览（给教研 / 校长）",
        [
            "第1课：建立信念 —— 动手就有作品，最难也能先拆开",
            "第2课：加深拆难 —— 游戏级难度 + 题型级拆解 + 高频验证",
            "第3课：加深质量 —— 别人能用 + 先懂再改 + 最小突破",
            "第4课：加深迁移 —— 同场双过关 + 自主叙事 + 证据闭环",
            "",
            "内容彼此独立｜能力螺旋上升｜每节都是完整结果课",
        ],
        tip="若只做体验课：优先第 2 课（互玩峰值高）或第 1 课（上手门槛低）。",
        accent=C_ACCENT2,
    )

    # closing
    s = new_slide(prs)
    add_bar(s, C_ACCENT)
    add_text(s, Inches(0.8), Inches(2.5), Inches(11.5), Inches(1), "只要我动手，问题就能解决。", size=32, bold=True, align=PP_ALIGN.LEFT)
    add_text(s, Inches(0.8), Inches(3.8), Inches(11.5), Inches(0.6), "Growth OS · 问通种子课　｜　课堂演示文稿 V0.1", size=16, color=C_MUTED)
    add_text(s, Inches(0.8), Inches(4.6), Inches(11.5), Inches(0.5), "教学文件配套：Growth_OS_四节种子课_双线缠绕版_V0.1.md", size=14, color=C_MUTED)

    # page numbers
    total = len(prs.slides)
    for i, slide in enumerate(prs.slides, 1):
        add_footer(slide, i, total)

    out = Path(__file__).resolve().parent / "Growth_OS_问通种子课_课堂PPT_V0.1.pptx"
    prs.save(str(out))
    print(f"Saved: {out}")
    print(f"Slides: {total}")
    return out


if __name__ == "__main__":
    build()

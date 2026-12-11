#!/usr/bin/env python3
"""Split Excel into 2 A4 PDFs. Absolute gate: text must not change."""
from __future__ import annotations

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
import openpyxl

font_path = '/Library/Fonts/Arial Unicode.ttf'
if not Path(font_path).exists():
    font_path = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
pdfmetrics.registerFont(TTFont('CJK', font_path))

OUT = Path('/Users/aixiaoxiang/Desktop')
MARGIN = 8 * mm
PAGE_W, PAGE_H = A4
CONTENT_W = PAGE_W - 2 * MARGIN

# Exact texts from Excel — DO NOT ALTER
TITLE = 'AI超级诊断系统-用最有效的方案解决薄弱环节，主动学，练测完成闭环，冲刺单科满分计划'

MORNING_TIPS = [
    '晨读技巧',
    '1. 观察窗外的世界2分钟：心里跟大脑对话，新的一天开始了，激活大脑',
    '2. 开创对着窗外新鲜空气深呼吸三次，心里跟大脑对话：早上利于记忆，我要记住我度过的内容，开启大脑存储功能',
    '3. 每一次读背速记之后合上书回忆一遍内容，如果很长就分段进行，重复次数不低于3次再继续，开启大脑记忆训练',
]
EVENING_TIPS = [
    '晚学技巧',
    '1. 数学：坐定后，心里与大脑对话：晚上安静，集中精力，认真分析，改掉粗心大意习惯，激活大脑注意力。然后深呼吸三口气开始学习',
    '2. 英语/语文：坐定后，心里与大脑对话：晚上安静，集中精力，我要记住背诵我所看到的重点尤其是语法和文章理解，激活大脑记忆功能',
    '3. 其他同上',
]

WEEKEND_NOTE = '选择一天考试/读书/拔高训练\n另一天自由安排'

AI_TITLE = 'AI沟通技巧（注意AI和人一样有时会犯错，所以要有质疑精神，不能迷信！！！！）'

SUBJECTS = ['数学/物理', '英语', '语文', '历史/生物/地理']
CORES = [
    '条件分析，推理，实操，证明，现象，公式应用 \n冷静与思考',
    '重复，记忆，语感，听力，单词，语法，文章 \n记忆与应用',
    '文字，词语，情感分析，理解，表达，阅读背诵  \n赏析，记忆与应用',
    '时间节点，现象，规律，经验，技巧，实操 \n理解，记忆，实操',
]

COL_MATH = [
    '1. 先组织好语言，把你对现象，公式，题目的理解讲给AI听，让AI发现你的思路错误，帮你纠正思路',
    '2. 问AI这个题目背后真实的考点，核心的知识点是什么',
    '3. 问AI这个公式或者考点有哪些类型的考法',
    '4. 问AI应该怎么迅速完全理解这个公式或知识点，确保下次相同考点的题目轻松搞定。',
    '5.问AI这个问题，知识点，考点，最科学高效的学习方式是什么',
    '6.让AI给出这个知识点，考点所有可能的备考到的难度中上等的题目，\n    做完后讲思路给AI听帮你找问题',
    '7. 要求AI举一反三，用最新考法出题，确保你能适应最新的考法，做完讲给AI听',
    '8.多问AI数学物理想要考试不丢分的最有效高效的学习锻炼方式是什么，让AI指点你',
]
COL_ENG = [
    '1. 问AI诊断你的问题背后是什么语法错误，正确的应是什么样',
    '2 问AI告诉你相关联或者接近的语法但用法完全不同的容易混淆的有哪些语法和用法',
    '3. 让AI给你区分容易混淆的语法，分别讲解，混合出题，确保区分清晰，下次不迷糊',
    '4. 问AI告诉你最快的记住单词，短语，语法，文章的方法',
    '5. 问AI你对文章的理解对不对，让AI指出你的理解的偏差',
    '6. 让AI举一反三，用相同考点比较经典，偏难的题目要测试你是否掌握，\n     做完讲给AI听',
    '7. 把你的作文给AI诊断，让AI分析作文指出不足之处，问AI同类作文\n    应该怎么提高写作水平',
    '8. 多问AI初中英语怎么做到不丢分，最有效，高效的锻炼方式是什么？让AI指点你',
]
COL_CN = [
    '1. 问AI这道题考点是什么，原文出处是哪里？',
    '2. 组织好语言把你对这个问题/段落/文章/阅读理解的理解讲给AI听让AI指出你的问题\n     ，帮你纠正',
    '3. 把你对文言文/成语/典故/词语的理解讲给AI听让AI指出你理解的偏差，帮你纠正',
    '4. 问AI应该怎么快速理解文章的主旨，搞清楚这篇文章的想传达什么，\n    有什么需要注意的考点',
    '5. 把你的作文给AI诊断，让AI分析作文指出不足之处，问AI同类作文应该\n     怎么提高写作水平。',
    '6. 把你的阅读理解给AI诊断，让AI诊断问题，问AI阅读理解应该怎么确保理解透彻，\n     不丢分',
    '7. 多问AI初中语文怎么做到不丢分，最有效，高效的锻炼方式是什么？让AI指点你',
]
COL_HIS = [
    '1. 如果是历史错题：问错在哪，考点是什么。多问一句当时的历史背景是什么，\n    发生了什么，造成了什么影响',
    '2. 如果是地理和生物：问错在哪，考点是什么，多问一句现象是什么，规律和经验是什么样的',
    '3. 多问对于历史的高效学习方案',
    '4. 多问地理和生物的解题技巧，现象和规律',
]

WARN1 = '！！！ 如果是粗心导致的问题，要慎重反思，警告自己，因为粗心大意关键时候很致命！！！'
CORE_TITLE = '与AI沟通核心要诀（很重要！！！）'
CORE_KEYS = [
    '1. AI像一个人或者是一个超级老师一样会分析，但分析需要材料，所以你想让AI发现你的不足并且指导你改正，必须让AI看到你的问题或者是错误或者是你心中的疑问',
    '2. AI就像一个侦探，你给它的资料越多，越详细，它帮你破案的速度就越快越准',
    '3. AI帮你发现薄弱环节，但需要你自己认真扎实的去补足这个薄弱，快速的修正自己的弱项，所以你遇到问题时多问AI是因为哪一项能力不够才会导致这种错误，然后立马补足能力，逐渐变的无懈可击',
    '4. AI喜欢严谨沟通方式，所以要动脑子思考，怎么能够用最短的话描述清楚你的问题，通常关键词越多AI就越懂你的意图',
    '5. AI能够透过现象看本质，即有时候错的是一个题，但是AI可以诊断出你哪一块的知识掌握的不扎实。只有把不足的能力补充好，同样题的题才不会反复出错',
    '6. AI是个高效学习专家，而且问题的解题思路也都各不相同，多跟AI沟通高效学习方式和解题方法，从而提高你的学习效率',
]
FOOT1 = '！！！切记：一道题的错误，往往是一类题不会，背后藏着一个你自己察觉不到的知识点薄弱环节，让AI帮你诊断出来是哪里没掌握好，你应该去掌握那个知识点，而不只是学会这道题！！！'
FOOT2 = '！！！警告：AI过于强大，但终究不是你的能力，充分利用AI加速帮你成长，而不应该用它偷懒帮你直接获取答案，否则前者会让你突飞猛进强大无匹。后者让你堕落！！！'

C_INK = HexColor('#1a1a1a')
C_LINE = HexColor('#2c3e50')
C_HEAD = HexColor('#1e3a5f')
C_HEAD2 = HexColor('#243447')
C_ACCENT = HexColor('#c45c26')
C_BG_SOFT = HexColor('#f4f6f8')
C_BG_TIP = HexColor('#eef2f6')
C_BG_WARN = HexColor('#fff4ec')
C_BG_CORE = HexColor('#f0f4f8')


def S(name, size, leading=None, color=C_INK, align=TA_LEFT):
    return ParagraphStyle(
        name,
        fontName='CJK',
        fontSize=size,
        leading=leading or (size + 2.2),
        textColor=color,
        alignment=align,
        spaceBefore=0,
        spaceAfter=0,
    )


def P(text, style):
    t = (text or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    t = t.replace('\n', '<br/>')
    return Paragraph(t, style)


def page_border(canvas, _doc):
    canvas.saveState()
    canvas.setStrokeColor(C_LINE)
    canvas.setLineWidth(1.2)
    canvas.rect(5 * mm, 5 * mm, PAGE_W - 10 * mm, PAGE_H - 10 * mm)
    canvas.setLineWidth(0.4)
    canvas.rect(6.2 * mm, 6.2 * mm, PAGE_W - 12.4 * mm, PAGE_H - 12.4 * mm)
    canvas.restoreState()


def build_page1(path: Path):
    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=7 * mm,
        bottomMargin=7 * mm,
    )
    story = []
    st_sec = S('sec', 12, 15, white, TA_CENTER)
    st_sub = S('sub', 10, 13, white, TA_CENTER)
    st_body = S('body', 7.8, 10.2, C_INK)
    st_th = S('th', 7.5, 9.5, white, TA_CENTER)
    st_td = S('td', 7.0, 9.0, C_INK, TA_CENTER)
    st_title_w = S('t1w', 11.2, 14, white, TA_CENTER)

    title_tbl = Table([[P(TITLE, st_title_w)]], colWidths=[CONTENT_W])
    title_tbl.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, -1), C_HEAD),
                ('TOPPADDING', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
                ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]
        )
    )
    story.append(title_tbl)
    story.append(Spacer(1, 3 * mm))

    left_w = CONTENT_W * 0.38
    right_w = CONTENT_W * 0.62
    heads = Table(
        [[P('高效技巧', st_sec), P('每日学习计划', st_sec)]],
        colWidths=[left_w, right_w],
    )
    heads.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (0, 0), C_ACCENT),
                ('BACKGROUND', (1, 0), (1, 0), C_HEAD2),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BOX', (0, 0), (-1, -1), 0.6, C_LINE),
                ('LINEAFTER', (0, 0), (0, 0), 0.6, white),
            ]
        )
    )
    story.append(heads)
    story.append(Spacer(1, 2 * mm))

    left_data = [[P(MORNING_TIPS[0], st_sub)]]
    for line in MORNING_TIPS[1:]:
        left_data.append([P(line, st_body)])
    left_data.append([P(EVENING_TIPS[0], st_sub)])
    for line in EVENING_TIPS[1:]:
        left_data.append([P(line, st_body)])

    left_tbl = Table(left_data, colWidths=[left_w - 2])
    left_tbl.setStyle(
        TableStyle(
            [
                ('BOX', (0, 0), (-1, -1), 0.7, C_LINE),
                ('INNERGRID', (0, 0), (-1, -1), 0.35, HexColor('#cfd6dd')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('BACKGROUND', (0, 0), (-1, 0), C_HEAD2),
                ('BACKGROUND', (0, 4), (-1, 4), C_HEAD2),
                ('BACKGROUND', (0, 1), (-1, 3), C_BG_TIP),
                ('BACKGROUND', (0, 5), (-1, -1), C_BG_SOFT),
            ]
        )
    )

    plan_data = [
        [P(x, st_th) for x in ['每日时间', '周一', '周二', '周三', '周四', '周五', '周六', '周日']],
        [
            P('晨读\n6:00～6:30', st_td),
            P('语文课文/作文', st_td),
            P('历史/道法速记', st_td),
            P('语文必背/作文', st_td),
            P('语文名著考点速记', st_td),
            P('新概念语法速记', st_td),
            P(WEEKEND_NOTE, st_td),
            P('', st_td),
        ],
        [
            P('晚学\n18:20 ～19:00', st_td),
            P('校内任务/物理', st_td),
            P('校内任务/数学', st_td),
            P('校内任务/历史/道法考点速记', st_td),
            P('校内任务/数学', st_td),
            P('校内任务/历史、道法考点速记', st_td),
            P('', st_td),
            P('', st_td),
        ],
        [
            P('19:00～19:50', st_td),
            P('英语/满分作文', st_td),
            P('英语', st_td),
            P('英语', st_td),
            P('英语', st_td),
            P('英语/满分作文', st_td),
            P('', st_td),
            P('', st_td),
        ],
        [
            P('19:50～21:40', st_td),
            P('数学', st_td),
            P('语文/作文/名著考点速记', st_td),
            P('数学', st_td),
            P('语文/阅读理解/名著考点', st_td),
            P('数学', st_td),
            P('', st_td),
            P('', st_td),
        ],
    ]
    tw = right_w - 2
    c0 = tw * 0.15
    cday = (tw - c0) / 7
    col_ws = [c0] + [cday] * 7
    right_tbl = Table(plan_data, colWidths=col_ws, rowHeights=[18, 78, 72, 58, 72])
    right_tbl.setStyle(
        TableStyle(
            [
                ('BOX', (0, 0), (-1, -1), 0.7, C_LINE),
                ('INNERGRID', (0, 0), (-1, -1), 0.35, HexColor('#cfd6dd')),
                ('BACKGROUND', (0, 0), (-1, 0), C_HEAD2),
                ('BACKGROUND', (0, 1), (0, -1), HexColor('#e8eef4')),
                ('BACKGROUND', (1, 1), (5, -1), white),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('LEFTPADDING', (0, 0), (-1, -1), 2.5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 2.5),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                # weekend note spans 周六+周日 columns across all body rows (as in Excel L4:M11)
                ('SPAN', (6, 1), (7, -1)),
                ('BACKGROUND', (6, 1), (7, -1), HexColor('#f3ebe3')),
            ]
        )
    )

    main = Table([[left_tbl, right_tbl]], colWidths=[left_w, right_w])
    main.setStyle(
        TableStyle(
            [
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('TOPPADDING', (0, 0), (-1, -1), 0),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(main)
    doc.build(story, onFirstPage=page_border, onLaterPages=page_border)
    print('wrote', path)


def build_page2(path: Path):
    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=6 * mm,
        bottomMargin=6 * mm,
    )
    story = []
    st_title = S('t2', 11, 13.5, white, TA_CENTER)
    st_subh = S('sh', 9, 11.5, white, TA_CENTER)
    st_core = S('core', 7.0, 9.0, C_INK, TA_LEFT)
    st_item = S('it', 6.6, 8.5, C_INK, TA_LEFT)
    st_warn = S('w', 8.0, 10.5, HexColor('#8b1e1e'), TA_CENTER)
    st_key_title = S('kt', 10, 12.5, white, TA_CENTER)
    st_key = S('k', 7.2, 9.3, C_INK, TA_LEFT)
    st_foot = S('f', 7.4, 9.6, HexColor('#6b2a10'), TA_LEFT)

    t = Table([[P(AI_TITLE, st_title)]], colWidths=[CONTENT_W])
    t.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, -1), C_ACCENT),
                ('TOPPADDING', (0, 0), (-1, -1), 7),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
                ('LEFTPADDING', (0, 0), (-1, -1), 5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 2 * mm))

    cw = CONTENT_W / 4
    head_row = [P(s, st_subh) for s in SUBJECTS]
    core_row = [P('核心\n' + c, st_core) for c in CORES]
    cols = [COL_MATH, COL_ENG, COL_CN, COL_HIS]
    max_n = max(len(c) for c in cols)
    item_rows = []
    for i in range(max_n):
        row = []
        for col in cols:
            row.append(P(col[i], st_item) if i < len(col) else P('', st_item))
        item_rows.append(row)

    data = [head_row, core_row] + item_rows
    tbl = Table(data, colWidths=[cw] * 4)
    tbl.setStyle(
        TableStyle(
            [
                ('BOX', (0, 0), (-1, -1), 0.8, C_LINE),
                ('INNERGRID', (0, 0), (-1, -1), 0.35, HexColor('#c5ced6')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 3.5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 3.5),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ('BACKGROUND', (0, 0), (-1, 0), C_HEAD),
                ('BACKGROUND', (0, 1), (-1, 1), HexColor('#e7eef5')),
                ('BACKGROUND', (0, 2), (0, -1), HexColor('#fafbfc')),
                ('BACKGROUND', (1, 2), (1, -1), HexColor('#f7f9fb')),
                ('BACKGROUND', (2, 2), (2, -1), HexColor('#fafbfc')),
                ('BACKGROUND', (3, 2), (3, -1), HexColor('#f7f9fb')),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 2 * mm))

    w1 = Table([[P(WARN1, st_warn)]], colWidths=[CONTENT_W])
    w1.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, -1), C_BG_WARN),
                ('BOX', (0, 0), (-1, -1), 0.8, C_ACCENT),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(w1)
    story.append(Spacer(1, 2 * mm))

    kt = Table([[P(CORE_TITLE, st_key_title)]], colWidths=[CONTENT_W])
    kt.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, -1), C_HEAD2),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(kt)

    key_tbl = Table([[P(k, st_key)] for k in CORE_KEYS], colWidths=[CONTENT_W])
    key_tbl.setStyle(
        TableStyle(
            [
                ('BOX', (0, 0), (-1, -1), 0.7, C_LINE),
                ('INNERGRID', (0, 0), (-1, -1), 0.3, HexColor('#cfd6dd')),
                ('BACKGROUND', (0, 0), (-1, -1), C_BG_CORE),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                ('TOPPADDING', (0, 0), (-1, -1), 3.5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(key_tbl)
    story.append(Spacer(1, 2 * mm))

    for txt in (FOOT1, FOOT2):
        ft = Table([[P(txt, st_foot)]], colWidths=[CONTENT_W])
        ft.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, -1), C_BG_WARN),
                    ('BOX', (0, 0), (-1, -1), 0.7, C_ACCENT),
                    ('TOPPADDING', (0, 0), (-1, -1), 5),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                    ('LEFTPADDING', (0, 0), (-1, -1), 6),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(ft)
        story.append(Spacer(1, 1.5 * mm))

    doc.build(story, onFirstPage=page_border, onLaterPages=page_border)
    print('wrote', path)


def integrity_check():
    wb = openpyxl.load_workbook('/Users/aixiaoxiang/Desktop/未命名表格.xlsx', data_only=True)
    ws = wb.active
    vals = []
    for r in range(1, ws.max_row + 1):
        for c in range(1, ws.max_column + 1):
            v = ws.cell(r, c).value
            if isinstance(v, str) and v.strip():
                vals.append(v)

    corpus = '\n'.join(
        [
            TITLE,
            '高效技巧',
            '每日学习计划',
            *MORNING_TIPS,
            *EVENING_TIPS,
            '每日时间',
            '周一',
            '周二',
            '周三',
            '周四',
            '周五',
            '周六',
            '周日',
            '晨读',
            '6:00～6:30',
            '语文课文/作文',
            '历史/道法速记',
            '语文必背/作文',
            '语文名著考点速记',
            '新概念语法速记',
            WEEKEND_NOTE,
            '晚学',
            '18:20 ～19:00',
            '校内任务/物理',
            '校内任务/数学',
            '校内任务/历史/道法考点速记',
            '校内任务/历史、道法考点速记',
            '19:00～19:50',
            '英语/满分作文',
            '英语',
            '19:50～21:40',
            '数学',
            '语文/作文/名著考点速记',
            '语文/阅读理解/名著考点',
            AI_TITLE,
            *SUBJECTS,
            '核心',
            *CORES,
            *COL_MATH,
            *COL_ENG,
            *COL_CN,
            *COL_HIS,
            WARN1,
            CORE_TITLE,
            *CORE_KEYS,
            FOOT1,
            FOOT2,
        ]
    )
    missing = []
    for v in vals:
        if v not in corpus and v.replace('\n', '') not in corpus.replace('\n', ''):
            missing.append(v)
    print('excel non-empty cells', len(vals))
    print('missing count', len(missing))
    for m in missing:
        print('MISSING:', repr(m[:160]))
    if missing:
        raise SystemExit('INTEGRITY FAIL: text altered or incomplete')
    print('INTEGRITY PASS: all Excel text preserved')


if __name__ == '__main__':
    p1 = OUT / '每日学习计划与高效技巧_A4.pdf'
    p2 = OUT / 'AI沟通技巧_A4.pdf'
    build_page1(p1)
    build_page2(p2)
    integrity_check()
    print('sizes', p1.stat().st_size, p2.stat().st_size)

#!/usr/bin/env python3
"""Speech 3: The Secret of the Birds — 符号终审清理版"""

from speech_docx import (
    L,
    new_doc,
    write_en_line,
    write_header,
    write_training,
    write_wordcount_note,
    write_zh_line,
)

OUT = "/Users/sunhailiang/sunhailiang/my-demo/car_app/演讲稿生成/第三篇_The_Secret_of_the_Birds_讨论版.docx"


def build():
    doc = new_doc()
    write_header(
        doc,
        "The Secret of the Birds",
        "候鸟的秘密",
        "战略储备稿终审版 · 约132词 · 目标朗读80–85秒（赛制90秒）· 赣榆湿地 · 致知→知行",
    )

    write_en_line(
        doc,
        L(
            "One", ("*", "spring"), ("*", "morning"), "by", "the", ("*", "Yellow"), ("*", "Sea"),
            "in", ("*", "Ganyu"), ",",
            "a", ("*", "silver"), ("*", "line"), "of", ("*", "birds"),
            ("*", "crossed"), "the", ("*", "sky"), ("↓",),
        ),
    )
    write_zh_line(doc, "一个春日的早晨，在赣榆的黄海边，一道银色的鸟线划过天空。")

    write_en_line(
        doc,
        L(
            "I", ("*", "stood"), ("*", "still"), "and", ("*", "wondered"), ",", ("/",),
            '"', ("*", "Where"), "are", "they", ("*", "going"), ("↑",), "?",
            ("*", "What"), ("*", "guides"), "them", ("*", "home"), ("↓",), '?"',
        ),
    )
    write_zh_line(doc, "我静静站着，心想：“它们要去哪里？又是什么为它们指路，送它们回家？”")

    write_en_line(
        doc,
        L(
            ("*", "Later"), "I", ("*", "learned"), "they", ("*", "follow"), "a", ("*", "long"),
            ("*", "sky"), ("*", "road"), ("//",),
            ("*", "resting"), "on", ("*", "Ganyu's"), ("*", "wetlands"),
            "like", ("*", "tired"), ("*", "guests"),
            "before", ("*", "flying"), ("*", "on"), ("↓",),
        ),
    )
    write_zh_line(doc, "后来我才明白：它们沿着一条悠长的天空之路前行，会在赣榆的湿地上歇脚，像疲惫的客人，稍作停留，再继续远行。")

    write_en_line(
        doc,
        L(
            "Their", ("*", "secret"), "is", "not", "only", "in", "their", ("*", "wings"), ("//",),
            "it", "is", "also", "in", "the", ("*", "mudflats"), "that", ("*", "feed"), "them", ",",
            "and", "in", ("*", "people"), "who", ("*", "keep"), "those", ("*", "shores"), ("*", "safe"), ("↓",),
        ),
    )
    write_zh_line(doc, "它们的秘密，不只藏在翅膀里——也藏在养活它们的滩涂里，藏在愿意守护这片海岸的人心里。")

    write_en_line(
        doc,
        L(
            ("*", "Suddenly"), ",", ("*", "beauty"), "was", "no", "longer", ("*", "enough"), ("↓",),
            "It", ("*", "asked"), "me", "to", ("*", "care"), ("//",),
            "and", ("‿",), "I", ("*", "answered"), ("↓",),
        ),
    )
    write_zh_line(doc, "忽然间，美已不够。它请我去呵护——而我回应了。")

    write_en_line(
        doc,
        L(
            ("*", "So"), "I", ("*", "began"), "to", ("*", "look"), ("*", "more"), ("*", "carefully"), ",",
            ("*", "share"), "what", ("‿",), "I", ("*", "learned"), ",",
            "and", ("*", "speak"), "for", "their", ("*", "quiet"), ("*", "resting"), ("*", "place"), ("↓",),
        ),
    )
    write_zh_line(doc, "于是我开始更仔细地看，把学到的讲给别人听，也为它们安静的歇脚处轻轻发声。")

    write_en_line(
        doc,
        L(
            ("*", "Now"), ",", "when", ("*", "wings"), ("*", "return"), "to", ("*", "Ganyu"), ",",
            "I", "don't", "only", ("*", "admire"), "the", ("*", "sky"), ("↓",),
        ),
    )
    write_zh_line(doc, "如今，当翅膀再次回到赣榆，我不只仰望天空的风景。")

    write_en_line(
        doc,
        L(
            "I", ("*", "listen"), ",", "I", ("*", "learn"), ",",
            "and", ("‿",), "I", ("*", "let"), "my", ("*", "young"), ("*", "voice"),
            ("*", "guard"), "a", ("*", "small"), ("*", "home"),
            "by", "the", ("*", "sea"), ("↓",),
        ),
        spacing_after=2,
    )
    write_zh_line(doc, "我倾听，我学习，也让我的少年之声，去守护海边这一个小小的家。", spacing_after=6)

    write_wordcount_note(doc, 132)

    write_training(
        doc,
        emotions=[
            "静美：开场 silver line —— 声音轻，像看一幅慢慢展开的画。",
            "疑惑：Where / What guides them home —— 停一停，眼里有追问。",
            "明悟：secret… wings / mudflats / people —— 稍慢，像把秘密轻轻揭开。",
            "坚定：beauty asked me to care… look · share · speak · young voice —— 稳而柔，是守护，不是喊口号。",
        ],
        body=[
            "站姿：开场微侧，像望海；说到 secret / voice 时回正对镜头。",
            "眼神：问句望斜上方；mudflats / shores 时可低头一瞬再抬起；结尾直视镜头。",
            "手势：① silver line —— 右手在空中轻划一道弧；② tired guests —— 双手微微一托；③ guard a small home —— 掌心向内轻轻护住，再慢慢打开。",
        ],
        keywords_en="silver line → Where / What → sky road · wetlands · guests → secret: wings + mudflats + people → beauty · care · answered → look · share · speak → young voice · small home",
        keywords_zh="中文串记：银色鸟线 → 去哪/谁指路 → 天空之路·湿地·客人 → 秘密：翅膀+滩涂+人心 → 美请我呵护·我回应 → 仔细看·分享·发声 → 少年之声守护小小的家",
    )

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    build()

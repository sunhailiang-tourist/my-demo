#!/usr/bin/env python3
"""Speech 2: A Small Act, A Big Change — 符号终审清理版"""

from speech_docx import (
    L,
    new_doc,
    write_en_line,
    write_header,
    write_training,
    write_wordcount_note,
    write_zh_line,
)

OUT = "/Users/sunhailiang/sunhailiang/my-demo/car_app/演讲稿生成/第二篇_A_Small_Act_A_Big_Change_讨论版.docx"


def build():
    doc = new_doc()
    write_header(
        doc,
        "A Small Act, A Big Change",
        "一件小事，一个大改变",
        "备用稿终审版 · 约145词 · 目标朗读80–85秒（赛制90秒）· 赣榆海边 · 知行主线",
    )

    write_en_line(
        doc,
        L(
            "One", ("*", "afternoon"), "on", ("‿",), "a", ("*", "Ganyu"), ("*", "beach"), ",",
            "I", ("*", "saw"), "a", ("*", "thin"), ("*", "plastic"), ("*", "bag"),
            ("*", "dancing"), "in", "the", ("*", "wind"), ("↓",),
        ),
    )
    write_zh_line(doc, "一天下午，在赣榆的海滩上，我看见一只薄薄的塑料袋在风里飞舞。")

    write_en_line(
        doc,
        L(
            "I", "almost", ("*", "walked"), ("*", "past"), "it", ("↓",),
            "It", "looked", "so", ("*", "small"), ",", "so", ("*", "ordinary"), ("↓",),
        ),
    )
    write_zh_line(doc, "我几乎要走开。它看起来那么小，那么普通。")

    write_en_line(
        doc,
        L(
            "But", "then", ("‿",), "I", ("*", "wondered"), ",", ("/",),
            '"', ("*", "Where"), "will", ("‿",), "it", ("*", "go"),
            "when", "the", ("*", "waves"), ("*", "come"), ("↓",), '?"',
        ),
    )
    write_zh_line(doc, "可我忽然想：“等海浪来了，它会去哪里？”")

    write_en_line(
        doc,
        L(
            "That", ("*", "little"), ("*", "question"), ("*", "made"), "me", ("*", "stop"), ("↓",),
            "I", ("*", "picked"), "it", ("‿",), "up", ("↓",),
            "Then", ("‿",), "I", ("*", "noticed"), ("*", "more"), ("*", "rubbish"),
            ("*", "hiding"), "in", "the", ("*", "sand"), ("↓",),
        ),
    )
    write_zh_line(doc, "这个小小的疑问，让我停下了脚步。我把它捡了起来。接着我发现，沙子里还藏着更多垃圾。")

    write_en_line(
        doc,
        L(
            "So", ("‿",), "I", ("*", "stayed"), "a", "little", ("*", "longer"), ("↓",),
            "I", ("*", "cleaned"), "what", ("‿",), "I", ("*", "could"), ",",
            "and", ("‿",), "I", ("*", "asked"), "my", ("*", "family"),
            "to", "help", ("*", "next"), ("*", "time"), ("↓",),
        ),
    )
    write_zh_line(doc, "于是我多留了一会儿。能清理的，我都清理了，还请家人下次一起帮忙。")

    write_en_line(
        doc,
        L(
            "That", ("*", "day"), ("*", "taught"), "me", "something", ("*", "simple"), ("//",),
            "a", ("*", "small"), ("*", "question"), "can", ("*", "lead"),
            "to", ("‿",), "a", ("*", "small"), ("*", "action"), ("↓",),
        ),
    )
    write_zh_line(doc, "那天教会我一件简单的事：一个小小的疑问，也能带来一个小小的行动。")

    write_en_line(
        doc,
        L(
            ("*", "Loving"), "the", ("*", "ocean"), "is", ("*", "easy"), "to", ("*", "say"), ("↓",),
            ("*", "Caring"), "for", ("‿",), "it", "is", ("‿",), "a", ("*", "choice"),
            "I", ("*", "make"), ("*", "again"), "and", "again", ("↓",),
        ),
    )
    write_zh_line(doc, "爱上海洋，话说起来很容易；真正去呵护它，却是我一次又一次做出的选择。")

    write_en_line(
        doc,
        L(
            ("*", "Now"), ",", "when", ("‿",), "I", ("*", "look"), "at", "the", ("*", "sea"), ",",
            "I", "don't", "only", ("*", "see"), ("*", "blue"), ("*", "water"), ("↓",),
        ),
    )
    write_zh_line(doc, "现在，当我望向大海，我不只看见蓝色的海水。")

    write_en_line(
        doc,
        L(
            "I", ("*", "see"), "a", ("*", "place"), "that", "needs", "my", ("*", "care"), ("//",),
            "and", ("‿",), "I", ("*", "answer"), "with", ("*", "hands"),
            "and", ("*", "voice"), ",",
            ("*", "one"), ("*", "small"), ("*", "bag"), "at", ("‿",), "a", ("*", "time"), ("↓",),
        ),
        spacing_after=2,
    )
    write_zh_line(doc, "我看见一个需要我去呵护的地方——于是我用手，也用声音回应，一次捡起一只小小的袋子。", spacing_after=6)

    write_wordcount_note(doc, 145)

    write_training(
        doc,
        emotions=[
            "平常：开场看见塑料袋 —— 语气轻松，像随口一提。",
            "疑惑：Where will it go… / That little question made me stop —— 停顿，真的在想，然后迈出第一步。",
            "行动：捡起、清理、请家人帮忙 —— 节奏稍稳，有做事的感觉。",
            "坚定：结尾 hands and voice… one small bag at a time —— 声音清楚，温柔有力，不喊口号。",
        ],
        body=[
            "站姿：双脚站稳，面向镜头；捡垃圾时可微微前倾，然后回正。",
            "眼神：问句看向远方像看海；说到 action 时看回镜头。",
            "手势：① plastic bag dancing —— 手指轻扬模仿飘动；② picked it up —— 做一次清楚的捡起动作；③ one small bag —— 右手向前轻轻递出。动作少而准。",
        ],
        keywords_en="plastic bag → almost walk past → Where will it go? → stop · pick up → more rubbish → stay · clean · family → small question → small action → loving / caring → care → action",
        keywords_zh="中文串记：塑料袋 → 差点走过 → 会去哪 → 停下·捡起 → 更多垃圾 → 多留·清理·家人 → 小疑问→小行动 → 爱易说·呵护是选择 → 行动回应",
    )

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    build()

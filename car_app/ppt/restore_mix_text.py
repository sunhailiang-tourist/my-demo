#!/usr/bin/env python3
"""
在原图 .bak 上就地修复错字（保留版式）。
用法: python restore_mix_text.py
注意: 坐标需与导出图一致；若仍有叠影，请用下方对照表在设计工具中改字。
"""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import shutil

SRC = Path(__file__).parent / "Mix_ 简洁极简 + bda00be5213c8b3c169f01ffdfa5e716.png"
BAK = SRC.parent / "Mix_ 简洁极简 + bda00be5213c8b3c169f01ffdfa5e716.png.bak"
FONT = "/System/Library/Fonts/STHeiti Light.ttc"

# 固定底色（从原图采样），避免 ring 采样到文字像素
COL = {
    "white": (255, 255, 255),
    "dk": (45, 45, 45),
    "org": (251, 231, 195),
    "pur": (87, 81, 113),
    "l3": (230, 245, 220),
    "l2": (217, 242, 238),
    "ag": (236, 243, 205),
    "teal": (197, 230, 230),
    "l1": (251, 228, 194),
}


def fnt(n):
    return ImageFont.truetype(FONT, n)


def over(im, box, lines, size, fill, color, align="center"):
    d = ImageDraw.Draw(im)
    d.rectangle(box, fill=fill)
    if isinstance(lines, str):
        lines = [lines]
    y = box[1] + 3
    for ln in lines:
        bb = d.textbbox((0, 0), ln, font=fnt(size))
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        x = box[0] + 6 if align == "left" else box[0] + (box[2] - box[0] - w) // 2
        d.text((x, y), ln, fill=color, font=fnt(size))
        y += h + 2


def main():
    if BAK.exists():
        shutil.copy2(BAK, SRC)
    im = Image.open(SRC).convert("RGB")
    W, DK = COL["white"], COL["dk"]

    over(
        im,
        (10, 74, 1366, 114),
        "应用开源大模型和AI开发框架 LangChain/Dify/RAG，基于教育专家和资深一线教师研制的知识图谱和教学法研制。",
        11,
        W,
        DK,
        "left",
    )
    im.save(SRC, quality=96)
    print(f"仅修复副标题行: {SRC}")
    print("其余错字请对照 图1乱码修正对照表.md 在设计工具中修改。")


if __name__ == "__main__":
    main()

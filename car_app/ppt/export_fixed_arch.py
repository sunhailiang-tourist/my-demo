#!/usr/bin/env python3
"""Export corrected architecture PNG from HTML (Playwright) or Pillow fallback."""

import sys
from pathlib import Path

ROOT = Path(__file__).parent
HTML = ROOT / "render_arch_fixed.html"
OUT = ROOT / "Mix_简洁极简-已修正.png"


def export_playwright():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1376, "height": 768}, device_scale_factor=2)
        page.goto(HTML.as_uri())
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT), type="png")
        browser.close()


def export_pillow():
    from PIL import Image, ImageDraw, ImageFont

    W, H = 1376, 768
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    def font(size, bold=False):
        path = "/System/Library/Fonts/STHeiti Light.ttc"
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            return ImageFont.load_default()

    f_title = font(28)
    f_sub = font(12)
    f_h = font(11)
    f_b = font(10)
    f_s = font(9)

    draw.rectangle([0, 0, W, 72], fill="#2E86DE")
    draw.text((24, 12), "数据飞轮与 AI 战略", fill="#FFFFFF", font=f_title)
    sub = "应用开源大模型和 AI 开发框架 LangChain / Dify / RAG，基于教育专家和资深一线教师研制的知识图谱和教学法研制。"
    draw.text((24, 46), sub, fill="#E3F2FD", font=f_sub)

    # Simplified: save HTML path hint if pillow-only
    draw.text((24, 200), "请使用 Playwright 导出高清版，或浏览器打开 render_arch_fixed.html 截图", fill="#333", font=f_h)
    draw.text((24, 230), f"HTML: {HTML}", fill="#666", font=f_s)
    img.save(OUT)


if __name__ == "__main__":
    try:
        export_playwright()
        print(f"OK (playwright): {OUT}")
    except Exception as e:
        print(f"Playwright failed: {e}", file=sys.stderr)
        try:
            export_pillow()
            print(f"Fallback: {OUT} — open render_arch_fixed.html for full quality")
        except Exception as e2:
            sys.exit(f"Export failed: {e2}")

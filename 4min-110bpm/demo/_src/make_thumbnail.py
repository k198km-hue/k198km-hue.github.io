#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4분 110박자 — YouTube 커스텀 썸네일(1280×720) 생성."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "demo" / "_src"
OUT = ROOT / "demo"

WS = Path("/workspace")
FONTS = {
    "med": str(WS / "work/money-making/newtake-2027/fonts/Pretendard-Medium.otf"),
    "sb": str(WS / "work/money-making/newtake-2027/fonts/Pretendard-SemiBold.otf"),
    "b": str(WS / "work/money-making/newtake-2027/fonts/Pretendard-Bold.otf"),
    "eb": str(WS / "work/money-taking/newtake-2027/fonts/Pretendard-ExtraBold.otf").replace("money-taking", "money-making"),
    "serif": "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf",
}
CREAM = (247, 245, 239)
INK = (18, 33, 27)
MUTED = (88, 100, 94)
GREEN = (14, 122, 82)
WHITE = (250, 248, 242)
W, H = 1280, 720


def f(k, s):
    return ImageFont.truetype(FONTS[k], s)


def phone(path: Path, h: int) -> Image.Image:
    shot = Image.open(path).convert("RGB")
    w = round(h * shot.width / shot.height)
    shot = shot.resize((w, h), Image.LANCZOS)
    b = 7
    fw, fh = w + b * 2, h + b * 2
    fr = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, fw - 1, fh - 1], radius=26, fill=(22, 38, 31, 255))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=20, fill=255)
    fr.paste(shot, (b, b), m)
    sh = Image.new("RGBA", (fw + 50, fh + 50), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([25, 30, 25 + fw, 30 + fh], radius=26, fill=(20, 30, 24, 80))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    out = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    out.alpha_composite(sh)
    out.alpha_composite(fr, (25, 25))
    return out


def main():
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)
    # 오른쪽 휴대폰 2대 (실제 라이브 화면)
    p1 = phone(SRC / "mobile" / "m_home.png", 560)
    p2 = phone(SRC / "mobile" / "m_running.png", 636)
    im.paste(p1, (705 - 25, 760 - p1.height + 14), p1)
    im.paste(p2, (972 - 25, 716 - p2.height + 10), p2)

    # 왼쪽 텍스트
    x = 56
    # 칩
    chip = "실제 라이브 화면 · 76초 시연"
    fc = f("eb", 21)
    cw = int(d.textlength(chip, font=fc)) + 34
    d.rounded_rectangle([x, 56, x + cw, 98], radius=10, fill=GREEN)
    d.text((x + 17, 63), chip, font=fc, fill=WHITE)

    t1 = "AI가 추천한 300곳,"
    t2 = "가장 가까운 AED까지"
    s = 62
    while d.textlength(t1, font=f("eb", s)) > 600 or d.textlength(t2, font=f("eb", s)) > 600:
        s -= 2
    d.text((x, 128), t1, font=f("eb", s), fill=INK)
    d.text((x, 128 + s + 14), t2, font=f("eb", s), fill=INK)

    y = 128 + (s + 14) * 2 + 44
    d.text((x - 4, y - 16), "418", font=f("serif", 138), fill=GREEN)
    w418 = d.textlength("418", font=f("serif", 138))
    d.text((x + w418 + 6, y + 88), "걸음", font=f("b", 40), fill=INK)
    d.text((x + w418 + 6, y + 18), "3분 29초", font=f("b", 34), fill=MUTED)
    y2 = y + 172
    d.line([x, y2, 640, y2], fill=(216, 210, 192), width=2)
    d.text((x, y2 + 20), "AI 답 168편 중 AED 언급 0편", font=f("b", 31), fill=INK)
    d.text((x, y2 + 64), "전국 AED 63,718건 · 4분 안 145곳, 밖 155곳", font=f("med", 26), fill=MUTED)

    im.save(OUT / "4min-110bpm-thumb.jpg", quality=92)
    im.save(OUT / "4min-110bpm-thumb.png")
    print("thumb saved", OUT / "4min-110bpm-thumb.jpg")


if __name__ == "__main__":
    main()

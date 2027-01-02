#!/usr/bin/env python3
"""영상 주요 장면 12컷 컨택트 시트(demo/contact_sheet.jpg) 생성."""
import subprocess, io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "demo"
FONT = "/workspace/work/money-making/newtake-2027/fonts/Pretendard-SemiBold.otf"
shots = [(2.0, "① 훅 — AI가 추천한 곳에서 누군가 쓰러지면?"),
         (9.0, "② 첫 화면 — 국립중앙박물관 418걸음 · 3분 29초"),
         (13.0, "③ [110박자 시작] — 3:59 · 480걸음 · 110bpm"),
         (22.0, "④ 4분 경과 — 0:00 · 이제는 119가 먼저"),
         (29.5, "⑤ AI 답 168편 중 AED 언급 0편 (2026-12-27 주)"),
         (36.5, "⑥ 전국 AED 63,718건 → 4분 안 145곳 · 밖 155곳"),
         (42.4, "⑦ 검색 '국립' → 국립중앙박물관(418걸음) 선택"),
         (45.0, "⑧ 장소 페이지 — 가까운 AED 3곳 · 운영시간"),
         (47.8, "⑨ GenRank 엔티티·질문 원문 링크"),
         (53.5, "⑩ 사각지대 155곳 — 독도 154,143걸음 · 88.93km"),
         (59.8, "⑪ ?state=error — 119 우선 · 마지막 성공 자료 표시"),
         (71.5, "⑫ 마무리 — 468쪽 · OG 468장 · 320~1440px · 출처")]
cols, cw, ch, cap = 3, 640, 360, 44
rows = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cw, rows * (ch + cap)), (247, 245, 239))
d = ImageDraw.Draw(sheet); f = ImageFont.truetype(FONT, 24)
for i, (t, caption) in enumerate(shots):
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(OUT / "4min-110bpm-demo.mp4"),
                          "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    im = Image.open(io.BytesIO(out)).convert("RGB").resize((cw, ch))
    x = (i % cols) * cw; y = (i // cols) * (ch + cap)
    sheet.paste(im, (x, y)); d.text((x + 14, y + ch + 8), caption, font=f, fill=(18, 33, 27))
sheet.save(OUT / "contact_sheet.jpg", quality=92)
print(sheet.size)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4분 110박자 — 60~80초 가로(1920×1080) 시연 영상 합성기.

입력:
  demo/_src/raw/session.webm (+ times.json)  — 라이브 사이트 실조작 녹화(1920×1080·25fps)
  demo/_src/tts/b1..b8.mp3 + narration.json    — 한국어 내레이션(TTS) + 자막 문구
  demo/_src/mobile/m_*.png, icon.png           — 휴대폰 실화면 캡처(390×844) · 브랜드 아이콘
출력 (demo/out/):
  video_only.mp4 · audio.wav · 4min-110bpm-demo.mp4 · 4min-110bpm-demo.srt · timeline.json

사용: python3 build_video.py [--stills t1 t2 ...]
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]          # work/4min-110bpm
SRC = ROOT / "demo" / "_src"
OUT = ROOT / "demo" / "out"
OUT.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1920, 1080, 25
ATEMPO = 1.10
F0 = 0.64            # 녹화 영상에서 사이트 첫 화면이 뜨는 시각(초) — detect_f0()가 덮어씀
TOTAL = 76.8
CARD_START = 62.60
CARD_XFADE = 0.55
CARD_B_IN = 0.55
CARD_C_IN = 7.75
VIDEO_END = 63.4     # 이 시각 이후부터는 카드만

WS = Path("/workspace")
FONTS = {
    "med": str(WS / "work/money-making/newtake-2027/fonts/Pretendard-Medium.otf"),
    "sb": str(WS / "work/money-making/newtake-2027/fonts/Pretendard-SemiBold.otf"),
    "b": str(WS / "work/money-making/newtake-2027/fonts/Pretendard-Bold.otf"),
    "eb": str(WS / "work/money-making/newtake-2027/fonts/Pretendard-ExtraBold.otf"),
    "reg": str(WS / "work/money-making/newtake-2027/fonts/Pretendard-Regular.otf"),
    "serif": "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf",
}

CREAM = (247, 245, 239)
INK = (18, 33, 27)
MUTED = (92, 104, 98)
GREEN = (14, 122, 82)
LINE = (216, 210, 192)
WHITE = (250, 248, 242)


# ------------------------------------------------------------------ timeline
def audio_dur(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def build_timeline() -> dict:
    cfg = json.loads((SRC / "narration.json").read_text())
    gaps = {"b1": 0.30, "b2": 0.25, "b3": 0.36, "b4": 0.67, "b5": 0.33, "b6": 1.92, "b7": 0.75, "b8": 0.35}
    splits_raw = {"b1": 2.85, "b3": 4.90, "b5": 10.40, "b6": 4.48, "b7": 10.14, "b8": 8.44}  # STT 단어 시각(원음성 기준)
    t = 0.0
    beats = []
    for b in cfg["beats"]:
        raw = audio_dur(SRC / "tts" / f"{b['id']}.mp3")
        dur = raw / ATEMPO
        start = t + gaps[b["id"]]
        end = start + dur
        cues = []
        if len(b["sub"]) == 1:
            cues.append([round(start, 3), round(end, 3), b["sub"][0]])
        else:
            sp = splits_raw[b["id"]] / ATEMPO
            cues.append([round(start, 3), round(start + sp, 3), b["sub"][0]])
            cues.append([round(start + sp, 3), round(end, 3), b["sub"][1]])
        beats.append({"id": b["id"], "start": round(start, 3), "end": round(end, 3), "raw": round(raw, 3), "cues": cues})
        t = end
    return {"beats": beats, "total": TOTAL}


TL = build_timeline()
CUES = [c for b in TL["beats"] for c in b["cues"]]


# ------------------------------------------------------------------ helpers
def clamp01(x: float) -> float:
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def eout(x: float) -> float:
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def seg(t: float, t0: float, dur: float) -> float:
    return clamp01((t - t0) / dur) if dur > 0 else (1.0 if t >= t0 else 0.0)


_fc: dict = {}


def font(k: str, size: int) -> ImageFont.FreeTypeFont:
    key = (k, size)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(FONTS[k], size)
    return _fc[key]


def wrap_text(text: str, f: ImageFont.FreeTypeFont, maxw: int) -> list[str]:
    if f.getlength(text) <= maxw:
        return [text]
    # 공백·쉼표 뒤에서 줄 나눔
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if f.getlength(trial) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def with_alpha(layer: Image.Image, a: float) -> Image.Image:
    if a >= 0.999:
        return layer
    out = layer.copy()
    al = out.getchannel("A").point(lambda v: int(v * a))
    out.putalpha(al)
    return out


# ------------------------------------------------------------------ detection
def detect_f0(webm: Path) -> float:
    """녹화 영상에서 사이트 첫 화면(백지 뒤 첫 내용) 프레임 시각."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(webm), "-t", "5", "-vf", "scale=64:36",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 36, 64, 3).astype(np.float32)
    std = a.std(axis=(1, 2, 3))
    for i in range(len(a)):
        if std[i] > 5 and i >= 3 and all(std[j] < 1.0 for j in range(max(0, i - 5), i)):
            return round(i / FPS, 3)
    # 폴백: std>5 첫 프레임
    for i in range(len(a)):
        if std[i] > 5:
            return round(i / FPS, 3)
    return 0.0


# ------------------------------------------------------------------ captions
SUB_FONT = "sb"
SUB_SIZE = 40
SUB_PAD_X, SUB_PAD_Y, SUB_GAP = 34, 20, 12
SUB_BOTTOM = 44


def cue_layer(text: str) -> tuple[Image.Image, tuple[int, int]]:
    f = font(SUB_FONT, SUB_SIZE)
    lines = wrap_text(text, f, 1500)
    widths = [f.getlength(l) for l in lines]
    tw = int(math.ceil(max(widths)))
    lh = SUB_SIZE + SUB_GAP
    th = lh * len(lines) - SUB_GAP
    bw, bh = tw + SUB_PAD_X * 2, th + SUB_PAD_Y * 2 + 6
    lay = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=18, fill=(13, 30, 24, 228))
    y = SUB_PAD_Y
    for l, wl in zip(lines, widths):
        d.text(((bw - wl) / 2, y), l, font=f, fill=(250, 248, 242, 255))
        y += lh
    x = (W - bw) // 2
    yy = H - SUB_BOTTOM - bh
    return lay, (x, yy)


CUE_LAYERS = [cue_layer(c[2]) for c in CUES]


# ------------------------------------------------------------------ beat chip
PERIOD = 60.0 / 110.0


def chip_layer(age: float, t_run: float) -> tuple[Image.Image, tuple[int, int]]:
    """110bpm 비트 표시(오른쪽 여백). t_run: 실행 시작 후 경과."""
    S = 340
    lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx = cy = S // 2
    phase = (t_run % PERIOD) / PERIOD
    # 바깥으로 퍼지는 링
    rr = 62 + 46 * phase
    alpha = int(235 * (1 - phase) ** 1.6)
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(14, 122, 82, alpha), width=7)
    # 원
    hot = phase < 0.30
    fill = (18, 92, 64, 255) if hot else (18, 36, 29, 255)
    d.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], fill=fill)
    f1 = font("eb", 44)
    f2 = font("sb", 21)
    w1 = d.textlength("110", font=f1)
    d.text((cx - w1 / 2, cy - 44), "110", font=f1, fill=(250, 248, 242, 255))
    w2 = d.textlength("회/분", font=f2)
    d.text((cx - w2 / 2, cy + 10), "회/분", font=f2, fill=(196, 226, 213, 255))
    return lay, (int(1763 - S / 2), int(800 - S / 2))


# ------------------------------------------------------------------ closing card
def _rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m


def _phone(img_path: Path, h: int = 540) -> Image.Image:
    shot = Image.open(img_path).convert("RGB")
    w = round(h * shot.width / shot.height)
    shot = shot.resize((w, h), Image.LANCZOS)
    b = 8
    fw, fh = w + b * 2, h + b * 2
    frame = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(frame)
    d.rounded_rectangle([0, 0, fw - 1, fh - 1], radius=30, fill=(22, 38, 31, 255))
    m = _rounded_mask((w, h), 23)
    frame.paste(shot, (b, b), m)
    # 그림자
    sh = Image.new("RGBA", (fw + 60, fh + 60), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([30, 34, 30 + fw, 34 + fh], radius=30, fill=(20, 30, 24, 70))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    out = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    out.alpha_composite(sh)
    out.alpha_composite(frame, (30, 30))
    return out


def build_layers():
    A = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(A)
    icon = Image.open(SRC / "mobile" / "icon.png").convert("RGBA").resize((94, 94), Image.LANCZOS)
    A.alpha_composite(icon, (98, 40))
    d.text((212, 30), "4분 110박자", font=font("eb", 96), fill=INK + (255,))
    d.text((102, 156), "AI가 추천한 그곳, 가장 가까운 자동심장충격기까지", font=font("med", 38), fill=MUTED + (255,))
    d.line([100, 224, 1820, 224], fill=LINE + (255,), width=2)

    B = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(B)
    rows = [
        ("468쪽", "정적 페이지", "장소 300 · 질문 28 · 테마 8 · 지역 128 · 상태 화면 7종"),
        ("468장", "공유 그림 (OG 1200×630)", "페이지마다 제목 · 설명 · canonical · JSON-LD"),
        ("0", "가로 넘침", "320 · 360 · 390 · 430 · 768 · 1440px 실측"),
    ]
    y = 252
    for i, (num, lab, sub) in enumerate(rows):
        d.line([100, y, 1010, y], fill=LINE + (255,), width=2)
        d.text((100, y + 22), num, font=font("serif", 76), fill=GREEN + (255,))
        d.text((404, y + 24), lab, font=font("b", 36), fill=INK + (255,))
        d.text((404, y + 76), sub, font=font("reg", 24), fill=MUTED + (255,))
        wsub = d.textlength(sub, font=font("reg", 24))
        assert 404 + wsub < 1060, (sub, 404 + wsub)
        y += 150
    d.line([100, y, 1010, y], fill=LINE + (255,), width=2)

    # 휴대폰 3대 (390×844 실화면)
    phones = [("m_home.png", "홈"), ("m_running.png", "110박자"), ("m_place.png", "장소 페이지")]
    ph = _phone(SRC / "mobile" / phones[0][0], 470)
    px, py = 1081, 236
    for i, (fn, lab) in enumerate(phones):
        pim = _phone(SRC / "mobile" / fn, 470)
        B.alpha_composite(pim, (px - 30, py - 30))
        px += pim.width - 60 + 20
    cap = "390px 휴대폰 실제 화면 — 320~1440px 가로 넘침 0"
    d.text((1081, 748), cap, font=font("reg", 24), fill=MUTED + (255,))

    C = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(C)
    d.line([100, 766, 1820, 766], fill=LINE + (255,), width=2)
    # LIVE 칩
    d.rounded_rectangle([100, 794, 210, 844], radius=12, fill=GREEN + (255,))
    f = font("eb", 27)
    tw = d.textlength("LIVE", font=f)
    d.text((155 - tw / 2, 803), "LIVE", font=f, fill=WHITE + (255,))
    d.text((232, 780), "k198km-hue.github.io/4min-110bpm", font=font("eb", 52), fill=INK + (255,))
    l1 = "출처: GenRank.com (2026-12-27 주 측정) · AED: 국립중앙의료원 전국 자동심장충격기 정보 (data.go.kr 15000652) · 좌표 © OpenStreetMap contributors"
    l2 = "코드·문서 github.com/k198km-hue/k198km-hue.github.io/tree/main/4min-110bpm · 응급 시 119 우선, 설치 위치 참고 정보이며 의학적 조언이 아닙니다."
    d.text((102, 866), l1, font=font("med", 26), fill=MUTED + (255,))
    d.text((102, 910), l2, font=font("reg", 24), fill=MUTED + (255,))
    print("card widths: l1", round(102 + d.textlength(l1, font=font("med", 26))), "l2", round(102 + d.textlength(l2, font=font("reg", 24))), "cap", round(1081 + d.textlength(cap, font=font("reg", 24))))
    return A, B, C


LA, LB, LC = build_layers()
CARD_AGE = TOTAL - CARD_START


def card_frame(tau: float) -> Image.Image:
    age = tau - CARD_START
    img = Image.new("RGB", (W, H), CREAM)
    img.paste(LA, (0, 0), LA)
    # B
    a_b = seg(age, CARD_B_IN, 0.5)
    if a_b > 0:
        dy = int((1 - eout(seg(age, CARD_B_IN, 0.6))) * 26)
        lay = with_alpha(LB, a_b)
        img.paste(lay, (0, dy), lay)
    # C
    a_c = seg(age, CARD_C_IN, 0.5)
    if a_c > 0:
        dy = int((1 - eout(seg(age, CARD_C_IN, 0.6))) * 26)
        lay = with_alpha(LC, a_c)
        img.paste(lay, (0, dy), lay)
    return img


# ------------------------------------------------------------------ frame compositor
def run_start_end():
    tj = json.loads((SRC / "raw" / "times.json").read_text())
    ev = {e["name"]: e["t"] for e in tj["events"]}
    return ev.get("click_start", 11.64), ev.get("nav_done", 18.80), ev


def source_reader(webm: Path):
    cmd = ["ffmpeg", "-v", "error", "-i", str(webm), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
    nbytes = W * H * 3

    def read():
        b = p.stdout.read(nbytes)
        if len(b) < nbytes:
            return None
        return np.frombuffer(b, dtype=np.uint8).reshape(H, W, 3)

    return p, read


def compose(out_video: Path):
    webm = next((SRC / "raw").glob("*.webm"))
    f0 = detect_f0(webm)
    run_s, run_e, ev = run_start_end()
    print(f"f0={f0} run={run_s:.2f}-{run_e:.2f}", flush=True)

    proc, read = source_reader(webm)
    cur = -1
    frame_buf = None

    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-level", "4.1", "-g", str(FPS * 2), "-movflags", "+faststart", str(out_video)]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    n_frames = int(round(TOTAL * FPS))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    t_start = time.time()
    for n in range(n_frames):
        tau = n / FPS
        card = None
        if tau < VIDEO_END:
            v = tau + f0
            src_i = int(round(v * FPS))
            while cur < src_i:
                buf = read()
                if buf is None:
                    break
                frame_buf = buf
                cur += 1
            if frame_buf is None:
                img = Image.new("RGB", (W, H), CREAM)
            else:
                img = Image.fromarray(frame_buf).copy()
            # 110bpm chip
            if run_s - 0.02 <= tau <= run_e:
                lay, pos = chip_layer(0, tau - run_s)
                img.paste(lay, pos, lay)
        if tau >= CARD_START:
            card = card_frame(tau)
            a = clamp01((tau - CARD_START) / CARD_XFADE)
            if tau < VIDEO_END and a < 1:
                img = Image.blend(img, card, a)
            else:
                img = card
        else:
            img = img
        # 자막(카드 포함 모든 구간 최상위)
        for (s, e, _), (lay, pos) in zip(CUES, CUE_LAYERS):
            if s - 0.02 <= tau < e:
                img.paste(lay, pos, lay)
                break
        # 끝 페이드
        if tau > TOTAL - 0.7:
            k = clamp01((tau - (TOTAL - 0.7)) / 0.7)
            img = Image.blend(img, black, k)
        enc.stdin.write(img.tobytes())
        if n % 250 == 0:
            print(f"  frame {n}/{n_frames} ({tau:.1f}s) {time.time() - t_start:.0f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    proc.kill()
    print("video encoded", out_video, flush=True)


# ------------------------------------------------------------------ audio
def build_audio(out_wav: Path):
    run_s, run_e, ev = run_start_end()
    SR = 48000
    dur = TOTAL
    n = int(dur * SR)
    mix = np.zeros((n, 2), dtype=np.float32)
    # 내레이션
    for b in TL["beats"]:
        mp3 = SRC / "tts" / f"{b['id']}.mp3"
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3), "-filter:a", f"atempo={ATEMPO}",
                              "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
        a = np.frombuffer(raw, dtype=np.float32)
        s = int(b["start"] * SR)
        e = min(n, s + len(a))
        mix[s:e, 0] += a[:e - s]
        mix[s:e, 1] += a[:e - s]
    # 110bpm 비트(880Hz 클릭) — [110박자 시작] 클릭 순간부터
    t = run_s
    k = 0
    while t < run_e - 0.05:
        ped = 0.5454545454545454
        L = int(0.13 * SR)
        tt = np.arange(L) / SR
        env = np.minimum(tt / 0.004, 1.0) * np.exp(-tt / 0.035)
        tone = 0.115 * np.sin(2 * np.pi * 880 * tt) * env
        s = int(round(t * SR))
        e = min(n, s + L)
        mix[s:e, 0] += tone[:e - s]
        mix[s:e, 1] += tone[:e - s]
        t += ped
        k += 1
    # 페이드 인/아웃
    fi = int(0.15 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    fo = int(0.7 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    peak = float(np.max(np.abs(mix)))
    print("audio peak", round(peak, 3), "beeps", k)
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    tmp = OUT / "_mix_raw.wav"
    import wave
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    # 라우드니스 정규화(단일 패스)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af",
                        "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", str(SR), "-c:a", "pcm_s16le", str(out_wav)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-500:])
        raise SystemExit("audio norm failed")
    tmp.unlink()
    print("audio ok", out_wav)


# ------------------------------------------------------------------ srt
def fmt_ts(s: float) -> str:
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


def write_srt(path: Path):
    out = []
    for i, (s, e, text) in enumerate(CUES, 1):
        out.append(f"{i}\n{fmt_ts(s)} --> {fmt_ts(e)}\n{text}\n")
    path.write_text("\n".join(out), encoding="utf-8")
    print("srt", path, len(CUES))


# ------------------------------------------------------------------ stills
def stills(times: list[float]):
    webm = next((SRC / "raw").glob("*.webm"))
    f0 = detect_f0(webm)
    run_s, run_e, ev = run_start_end()
    qa = OUT / "stills"
    qa.mkdir(exist_ok=True)
    for tau in times:
        card = card_frame(tau) if tau >= CARD_START else None
        if tau < VIDEO_END:
            v = tau + f0
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{v:.3f}", "-i", str(webm), "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            img = Image.frombytes("RGB", (W, H), raw[: W * H * 3])
            if run_s - 0.02 <= tau <= run_e:
                lay, pos = chip_layer(0, tau - run_s)
                img.paste(lay, pos, lay)
        else:
            img = Image.new("RGB", (W, H), CREAM)
        if card is not None:
            a = clamp01((tau - CARD_START) / CARD_XFADE)
            if tau < VIDEO_END and a < 1:
                img = Image.blend(img, card, a)
            else:
                img = card
        for (s, e, _), (lay, pos) in zip(CUES, CUE_LAYERS):
            if s - 0.02 <= tau < e:
                img.paste(lay, pos, lay)
                break
        p = qa / f"still_{tau:05.1f}.png"
        img.save(p)
        print("still", p)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--stills":
        stills([float(x) for x in sys.argv[2:]])
        return
    (OUT / "timeline.json").write_text(json.dumps(TL, ensure_ascii=False, indent=1))
    for b in TL["beats"]:
        print(b["id"], b["start"], b["end"], [c[2][:24] for c in b["cues"]])
    write_srt(OUT / "4min-110bpm-demo.srt")
    build_audio(OUT / "audio.wav")
    compose(OUT / "video_only.mp4")


if __name__ == "__main__":
    main()

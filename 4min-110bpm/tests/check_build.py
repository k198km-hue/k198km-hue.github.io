#!/usr/bin/env python3
"""D4 — 빌드 산출물(site/dist) 전수 검사.

검사 항목: 키 노출 0 · 깨진 내부 링크 0 · 중복 title 0 · 페이지 수 · 메타/OG/JSON-LD · GenRank 링크·측정 주 표기 ·
필수 문구·상태 화면 7종 · 금지 디자인 토큰(그라데이션·이모지) · sitemap/robots · OG PNG 1200×630 · 실측 수치 일치.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
from html import unescape
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "site" / "dist"
P = json.loads((ROOT / "data" / "places.json").read_text(encoding="utf-8"))
AUD = json.loads((ROOT / "data" / "genrank_real_audit.json").read_text(encoding="utf-8"))
WEEK = P["week_start"]
SITE = "https://k198km-hue.github.io/4min-110bpm"

fails: list[str] = []


def fail(msg: str):
    fails.append(msg)


html_files = sorted(DIST.rglob("*.html"))
if not html_files:
    print("FAIL: no html")
    sys.exit(1)

# ---------- 1) 페이지 수
p_dirs = [d for d in (DIST / "p").iterdir() if d.is_dir()] if (DIST / "p").exists() else []
q_dirs = [d for d in (DIST / "q").iterdir() if d.is_dir()] if (DIST / "q").exists() else []
c_dirs = [d for d in (DIST / "c").iterdir() if d.is_dir()] if (DIST / "c").exists() else []
r_dirs = [d for d in (DIST / "r").iterdir() if d.is_dir()] if (DIST / "r").exists() else []
if len(p_dirs) != 300:
    fail(f"/p/ pages {len(p_dirs)} != 300")
if len(q_dirs) != 28:
    fail(f"/q/ pages {len(q_dirs)} != 28")
if len(c_dirs) != 8:
    fail(f"/c/ pages {len(c_dirs)} != 8")
if len(r_dirs) < 20:
    fail(f"/r/ pages {len(r_dirs)} < 20")
for must in [DIST / "index.html", DIST / "about" / "index.html", DIST / "aed" / "none" / "index.html",
             DIST / "q" / "index.html", DIST / "404.html", DIST / "sitemap.xml", DIST / "robots.txt",
             DIST / "static" / "style.css", DIST / "static" / "app.js", DIST / "static" / "places-index.js"]:
    if not must.exists():
        fail(f"missing {must.relative_to(DIST)}")

# ---------- 2) 전 페이지 공통: title 중복 0, 메타·OG·JSON-LD·GenRank·측정 주
titles: dict[str, str] = {}
og_refs: set[str] = set()
for f in html_files:
    relp = str(f.relative_to(DIST))
    t = f.read_text(encoding="utf-8")
    m = re.search(r"<title>(.*?)</title>", t, re.S)
    if not m or not m.group(1).strip():
        fail(f"{relp}: no title")
        continue
    title = unescape(m.group(1))
    if title in titles:
        fail(f"duplicate title: {title!r} in {relp} and {titles[title]}")
    titles[title] = relp
    if relp == "404.html":
        continue
    for pat, name in [
        (r'<meta name="description" content="(.+?)">', "description"),
        (r'<link rel="canonical" href="(.+?)">', "canonical"),
        (r'<meta property="og:title" content="(.+?)">', "og:title"),
        (r'<meta property="og:description" content="(.+?)">', "og:description"),
        (r'<meta property="og:image" content="(.+?)">', "og:image"),
        (r'<meta property="og:url" content="(.+?)">', "og:url"),
    ]:
        mm = re.search(pat, t, re.S)
        if not mm or not mm.group(1).strip():
            fail(f"{relp}: missing {name}")
    if 'application/ld+json' not in t:
        fail(f"{relp}: missing JSON-LD")
    if WEEK not in t:
        fail(f"{relp}: missing week {WEEK}")
    if "genrank.com/ko-kr/" not in t:
        fail(f"{relp}: missing GenRank link")
    if "출처: GenRank.com" not in t:
        fail(f"{relp}: missing source notice")
    mm = re.search(r'<meta property="og:image" content="(.+?)">', t)
    if mm:
        og = mm.group(1)
        if not og.startswith(SITE + "/"):
            fail(f"{relp}: og:image not absolute site url: {og}")
        else:
            og_refs.add(urllib.parse.unquote(og[len(SITE) + 1:]))

# ---------- 3) 깨진 내부 링크 0 + 내부 링크가 상대경로인지
ATTR_RE = re.compile(r'(?:href|src)="([^"]+)"')
n_links = 0
for f in html_files:
    t = f.read_text(encoding="utf-8")
    for href in ATTR_RE.findall(t):
        href = unescape(href).strip()
        if not href or href.startswith(("http://", "https://", "mailto:", "tel:", "javascript:", "data:", "#")):
            continue
        n_links += 1
        if href.startswith("/"):
            fail(f"{f.relative_to(DIST)}: root-relative link {href} (GitHub Pages 하위 경로에서 깨짐)")
            continue
        path = href.split("#")[0].split("?")[0]
        path = urllib.parse.unquote(path)
        if not path:
            continue
        target = (f.parent / path).resolve()
        try:
            target.relative_to(DIST.resolve())
        except ValueError:
            fail(f"{f.relative_to(DIST)}: link escapes dist: {href}")
            continue
        if path.endswith("/"):
            ok = (target / "index.html").exists()
        else:
            ok = target.exists() or (target / "index.html").exists()
        if not ok:
            fail(f"{f.relative_to(DIST)}: broken link {href}")

# ---------- 4) 키 노출 0 (패턴 + 실제 키 값)
KEY_PAT = re.compile(r"grk_[A-Za-z0-9]{8,}|serviceKey=[0-9A-Za-z%]{16,}|DATA_GO_KR_KEY=[^\s<]{8,}|GENRANK_API_KEY=[^\s<]{8,}")
secrets: list[str] = []
for name in ("aed.env", "genrank.env"):
    p = Path.home() / ".config" / name
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                v = line.split("=", 1)[1].strip().strip('"').strip("'")
                if len(v) >= 12:
                    secrets.append(v)
text_ext = {".html", ".js", ".css", ".json", ".xml", ".txt", ".svg"}
scanned = 0
for f in DIST.rglob("*"):
    if f.is_file() and f.suffix in text_ext:
        scanned += 1
        t = f.read_text(encoding="utf-8", errors="ignore")
        if KEY_PAT.search(t):
            fail(f"key-like string in dist/{f.relative_to(DIST)}")
        for s in secrets:
            if s in t:
                fail(f"real key value leaked in dist/{f.relative_to(DIST)}")

# ---------- 5) 금지 디자인 토큰
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF]")
for f in DIST.rglob("*"):
    if f.is_file() and f.suffix in {".html", ".css", ".js"}:
        t = f.read_text(encoding="utf-8", errors="ignore")
        if "gradient(" in t.lower():
            fail(f"gradient found in {f.relative_to(DIST)}")
        if EMOJI_RE.search(t):
            fail(f"emoji found in {f.relative_to(DIST)}")

# ---------- 6) 첫 화면 필수 요소
home = (DIST / "index.html").read_text(encoding="utf-8")
for needle in ["AI 답 168편 중 AED 언급 0편", "110박자 시작", "4:00", "480", "id=\"gauge\"", "id=\"clock\"",
               "가까운 곳 검색", "id=\"search-input\"", "대표 장소 바로가기", "tel:119", "119가 먼저",
               "state=error", "state=slow4", "state=slow8", "state=empty", "state=noaded", "state=done", "state=denied"]:
    if needle not in home:
        fail(f"home missing {needle!r}")
if 'id="stepsBig"' not in home:
    fail("home missing big steps answer")
# 첫 화면에 표·대시보드 없음
if "<table" in home:
    fail("home contains <table>")

# ---------- 7) app.js 필수 로직·상태 문구
appjs = (DIST / "static" / "app.js").read_text(encoding="utf-8")
for needle in ["60000 / 110", "240000", "TOTAL_STEPS = 480", "navigator.vibrate", "DeviceMotionEvent",
               "tel:119", "wakeLock", "stateCopy"]:
    if needle not in appjs:
        fail(f"app.js missing {needle!r}")
for key in ["error", "slow4", "slow8", "empty", "noaded", "done", "denied"]:
    if f"{key}:" not in appjs:
        fail(f"app.js missing state key {key}")
for text in ["AED 목록을 받지 못했습니다. 지금은 119에 신고가 먼저입니다.",
             "기기 목록을 불러오는 중입니다.",
             "연결이 느립니다. 저장한 목록으로 보여 드립니다.",
             "이번 주 AI가 추천한 이 지역의 장소가 없습니다.",
             "4분(480걸음) 안에 AED가 없습니다. 가장 가까운 기기는",
             "4분이 지났습니다. 이제는 119가 먼저입니다.",
             "위치를 켜지 않아도 장소 이름으로 찾을 수 있습니다."]:
    if text not in appjs:
        fail(f"app.js missing state copy {text!r}")
for text in ["이 기기에서는 걸음을 세지 못합니다. 화면을 두 번씩 탭하세요."]:
    if text not in appjs:
        fail(f"app.js missing fallback copy {text!r}")

# ---------- 8) 장소 페이지 300개 내용 검사
for p in P["places"]:
    f = DIST / "p" / p["slug"] / "index.html"
    if not f.exists():
        fail(f"missing place page {p['slug']}")
        continue
    t = f.read_text(encoding="utf-8")
    e_link = "https://www.genrank.com/ko-kr/e/" + urllib.parse.quote(p["slug"], safe="-_.~")
    if e_link not in t:
        fail(f"{p['slug']}: missing entity link")
    if "https://www.genrank.com/ko-kr/q/" not in t:
        fail(f"{p['slug']}: missing question link")
    if str(p["nearest_steps"]) not in t:
        fail(f"{p['slug']}: nearest steps {p['nearest_steps']} not shown")
    if "110박자 시작" not in t or 'id="gauge"' not in t:
        fail(f"{p['slug']}: missing 110bpm stage")
    if "Place" not in t or "FAQPage" not in t:
        fail(f"{p['slug']}: missing Place/FAQ JSON-LD")
    if p["in4"] and f"{p['nearest_steps']}걸음" not in t:
        fail(f"{p['slug']}: missing in4 steps label")
    if not p["in4"] and "4분(480걸음) 안에 AED가 없습니다" not in t:
        fail(f"{p['slug']}: missing over4 warning")
    # 제목 규칙
    m = re.search(r"<title>(.*?)</title>", t)
    if m and p["name"] not in m.group(1):
        fail(f"{p['slug']}: place name missing from title")

# ---------- 9) 질문·테마·지역·사이트맵
for q in P["questions"]:
    f = DIST / "q" / q["slug"] / "index.html"
    t = f.read_text(encoding="utf-8")
    if "AED 0편" not in t:
        fail(f"q/{q['slug']}: missing AED 0편")
    if f"답한 {q['responses_ok']}편" not in t and f"답 {q['responses_ok']}편" not in t:
        fail(f"q/{q['slug']}: missing answer count")
for c in P["themes"]:
    if not (DIST / "c" / c["key"] / "index.html").exists():
        fail(f"missing theme {c['key']}")
none_html = (DIST / "aed" / "none" / "index.html").read_text(encoding="utf-8")
if P["stats"]["over4"] == 0:
    fail("stats over4 = 0 unexpected")
if f"장소 {P['stats']['over4']}곳" not in none_html:
    fail("aed/none missing over4 count")
if str(P["stats"]["geocode_no_result"]) not in none_html:
    fail("aed/none missing no_result count")
about = (DIST / "about" / "index.html").read_text(encoding="utf-8")
for needle in ["63,718", "15000652", "Nominatim", "하버사인", "0000~2359", "119 우선"]:
    if needle not in about:
        fail(f"about missing {needle!r}")

sm = (DIST / "sitemap.xml").read_text(encoding="utf-8")
locs = re.findall(r"<loc>(.*?)</loc>", sm)
if len(locs) != len(html_files) - 1:
    fail(f"sitemap urls {len(locs)} != pages {len(html_files) - 1}")
if len(set(locs)) != len(locs):
    fail("sitemap has duplicate urls")
for loc in locs:
    if not loc.startswith(SITE + "/"):
        fail(f"sitemap loc not site url: {loc}")
        continue
    path = urllib.parse.unquote(loc[len(SITE) + 1:])
    f = DIST / path / "index.html" if path.endswith("/") or path == "" else DIST / path
    if not f.exists():
        fail(f"sitemap loc missing file: {loc}")
robots = (DIST / "robots.txt").read_text(encoding="utf-8")
if f"Sitemap: {SITE}/sitemap.xml" not in robots or "Allow: /" not in robots:
    fail("robots.txt wrong")

# ---------- 10) OG 이미지 1200×630, 참조 누락 0
og_files = {str(f.relative_to(DIST)) for f in (DIST / "og").rglob("*.png")}
if og_refs != og_files:
    miss = og_refs - og_files
    extra = og_files - og_refs
    if miss:
        fail(f"og:image refs without file: {sorted(miss)[:5]}")
    if extra:
        fail(f"og png not referenced: {sorted(extra)[:5]}")
for relp in sorted(og_files):
    with Image.open(DIST / relp) as im:
        if im.size != (1200, 630):
            fail(f"{relp}: og size {im.size}")
            break

# ---------- 11) 공개 스냅샷
dp = json.loads((DIST / "data" / "places.json").read_text(encoding="utf-8"))
if len(dp["places"]) != 300:
    fail("dist/data/places.json places != 300")
if dp["stats"]["in4"] + dp["stats"]["over4"] != 300:
    fail("stats in4+over4 != 300")
if dp["stats"]["in4"] != sum(1 for x in dp["places"] if x["in4"]):
    fail("stats in4 mismatch")

print(f"scanned html={len(html_files)} textfiles={scanned} internal_links={n_links} og={len(og_files)} sitemap={len(locs)}")
print(f"places={len(p_dirs)} questions={len(q_dirs)} themes={len(c_dirs)} regions={len(r_dirs)} | in4={P['stats']['in4']} over4={P['stats']['over4']}")
if fails:
    print(f"FAIL ({len(fails)})")
    for x in fails[:60]:
        print(" -", x)
    sys.exit(1)
print("OK — build check passed")

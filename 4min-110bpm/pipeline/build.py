#!/usr/bin/env python3
"""D3 — 「4분 110박자」 정적 사이트 빌더.

입력: data/places.json (D2 실측), data/genrank_real_audit.json, data/genrank/questions_index.json, data/aed/aed_meta.json
출력: site/dist/ — index.html, q/, c/, r/, p/, aed/none/, about/, 404.html, static/, og/*.png, data/, sitemap.xml, robots.txt

원칙: 키 없음, 방문자 브라우저 API 호출 0. 모든 숫자는 data/places.json 실측값에서만 나온다.
"""
from __future__ import annotations

import html
import json
import shutil
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE_DIR = ROOT / "site"
DIST = SITE_DIR / "dist"
ASSETS = SITE_DIR / "assets"
PLACES_FILE = DATA / "places.json"
AUDIT_FILE = DATA / "genrank_real_audit.json"
QINDEX_FILE = DATA / "genrank" / "questions_index.json"
AED_META_FILE = DATA / "aed" / "aed_meta.json"

SITE = "https://k198km-hue.github.io/4min-110bpm"
KST = timezone(timedelta(hours=9))

FONT_DIRS = ["/workspace/work/money-making/_build/fonts", "/workspace/work/money-making/newtake-2027/fonts",
             "/workspace/work/money-making/genrank-korea-route/assets/fonts_src"]
FONT_NAMES = {
    "xbold": ["Pretendard-ExtraBold.otf", "Pretendard-Bold.otf"],
    "bold": ["Pretendard-Bold.otf", "Pretendard-SemiBold.otf"],
    "med": ["Pretendard-Medium.otf", "Pretendard-Regular.otf"],
    "reg": ["Pretendard-Regular.otf"],
}
_font_cache: dict = {}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def enc_path(path: str) -> str:
    """경로(한글 포함)를 URL 용으로 퍼센트 인코딩한다. '/' 는 유지."""
    parts = path.split("/")
    return "/".join(urllib.parse.quote(seg, safe="-_.~") if seg else seg for seg in parts)


def site_url(route: str) -> str:
    return SITE + "/" + enc_path(route)


def depth_of(route: str) -> int:
    return len([s for s in route.split("/") if s])


def rel(prefix: str, route: str, query: str = "") -> str:
    return prefix + enc_path(route) + query


def genrank_e(slug: str) -> str:
    return "https://www.genrank.com/ko-kr/e/" + urllib.parse.quote(slug, safe="-_.~")


def genrank_q(slug: str) -> str:
    return "https://www.genrank.com/ko-kr/q/" + urllib.parse.quote(slug, safe="-_.~")


def genrank_c(key: str) -> str:
    return "https://www.genrank.com/ko-kr/c/" + urllib.parse.quote(key, safe="-_.~")


# ------------------------------------------------------------------ 폰트·OG
def font_path(kind: str) -> str:
    for d in FONT_DIRS:
        for n in FONT_NAMES[kind]:
            p = Path(d) / n
            if p.exists():
                return str(p)
    return "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(font_path(kind), size)
    return _font_cache[key]


def wrap_chars(draw, text: str, f, max_w: int) -> list[str]:
    """한글은 글자 단위, 공백은 단어 경계로 줄바꿈."""
    lines: list[str] = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        trial = cur + ch
        if draw.textlength(trial, font=f) <= max_w or not cur:
            cur = trial
        else:
            # 공백 직전에서 자르기 시도
            if " " in cur and ch != " ":
                head, tail = cur.rsplit(" ", 1)
                lines.append(head)
                cur = tail + ch
            else:
                lines.append(cur)
                cur = ch
    if cur:
        lines.append(cur)
    return lines[:4]


def make_og(path: Path, kicker: str, title: str, stat: str, stat_color: str, sub: str, foot: str,
            title_size: int = 62, stat_size: int = 96):
    img = Image.new("RGB", (1200, 630), "#F7F5EF")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 16, 630], fill="#151515")
    d.rectangle([70, 54, 94, 78], fill="#0E7A52")
    d.text((108, 48), "4분 110박자", font=font("xbold", 32), fill="#151515")
    d.text((1132, 54), kicker, font=font("med", 24), fill="#5B5B55", anchor="ra")
    d.line([70, 104, 1132, 104], fill="#D9D4C7", width=2)

    y = 132
    tf = font("xbold", title_size)
    lines = wrap_chars(d, title, tf, 1056)
    for ln in lines:
        d.text((70, y), ln, font=tf, fill="#151515")
        y += int(title_size * 1.18)
    y += 14
    sf = font("xbold", stat_size)
    # stat 이 너무 넓으면 줄인다
    while d.textlength(stat, font=sf) > 1060 and stat_size > 44:
        stat_size -= 6
        sf = font("xbold", stat_size)
    d.text((70, y), stat, font=sf, fill=stat_color)
    y += int(stat_size * 1.15) + 8
    mf = font("med", 28)
    for ln in wrap_chars(d, sub, mf, 1056)[:2]:
        d.text((70, y), ln, font=mf, fill="#151515")
        y += 36
    d.line([70, 556, 1132, 556], fill="#D9D4C7", width=2)
    d.text((70, 572), foot, font=font("reg", 23), fill="#5B5B55")
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


# ------------------------------------------------------------------ 공통 레이아웃
HEAD_SVG = ('<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 28C10 23 3 18.4 3 11.7 3 7.4 6.3 4.5 10 4.5c2.6 0 4.8 1.4 6 3.6 '
            '1.2-2.2 3.4-3.6 6-3.6 3.7 0 7 2.9 7 7.2C29 18.4 22 23 16 28z" fill="#0E7A52"/><path d="M17.4 7 10.6 17.2h4.6L13.6 '
            '25l7.8-11.4h-4.8z" fill="#F7F5EF"/></svg>')

PULSE_SVG = ('<svg viewBox="0 0 32 32"><path d="M16 28C10 23 3 18.4 3 11.7 3 7.4 6.3 4.5 10 4.5c2.6 0 4.8 1.4 6 3.6 '
             '1.2-2.2 3.4-3.6 6-3.6 3.7 0 7 2.9 7 7.2C29 18.4 22 23 16 28z" fill="#0E7A52"/><path d="M17.4 7 10.6 17.2h4.6L13.6 '
             '25l7.8-11.4h-4.8z" fill="#F7F5EF"/></svg>')


class Site:
    def __init__(self):
        self.P = json.loads(PLACES_FILE.read_text(encoding="utf-8"))
        self.A = json.loads(AUDIT_FILE.read_text(encoding="utf-8"))
        self.QI = json.loads(QINDEX_FILE.read_text(encoding="utf-8"))
        self.AM = json.loads(AED_META_FILE.read_text(encoding="utf-8")) if AED_META_FILE.exists() else {}
        self.week = self.P["week_start"]
        self.models = list(self.A.get("per_model", {}).keys())
        self.M = len(self.models)
        self.by_slug = {p["slug"]: p for p in self.P["places"]}
        self.themes_by_key = {t["key"]: t for t in self.P["themes"]}
        self.q_by_slug = {q["slug"]: q for q in self.P["questions"]}
        self.aed_date = (self.P.get("aed_snapshot", {}).get("fetched_at_kst") or "")[:10]
        self.generated = self.P.get("generated_at_kst", "")[:10]
        self.pages: list[tuple[str, str, str]] = []  # (route, title, og_route) for sitemap
        self.og_queue: list[dict] = []
        self.rep = next((p for p in self.P["places"] if p["in4"]), self.P["places"][0])
        self.qindex_by_slug = {q["slug"]: q for q in self.QI["questions"]}

    # ---------- 레이아웃
    def layout(self, route: str, title: str, desc: str, og_route: str, jsonld, body: str, *,
               body_attrs: str = "", scripts: str = "", noindex: bool = False, absolute: bool = False) -> str:
        depth = depth_of(route)
        prefix = (SITE + "/") if absolute else ("../" * depth)
        canonical = site_url(route)
        og_url = site_url(og_route) if og_route else ""
        ld = json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/") if jsonld else ""
        head = [
            '<!doctype html>', '<html lang="ko">', '<head>', '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
            f'<title>{esc(title)}</title>',
            f'<meta name="description" content="{esc(desc)}">',
            f'<link rel="canonical" href="{esc(canonical)}">',
        ]
        if noindex:
            head.append('<meta name="robots" content="noindex">')
        head += [
            '<meta property="og:type" content="website">',
            '<meta property="og:site_name" content="4분 110박자">',
            f'<meta property="og:title" content="{esc(title)}">',
            f'<meta property="og:description" content="{esc(desc)}">',
            f'<meta property="og:url" content="{esc(canonical)}">',
        ]
        if og_url:
            head += [f'<meta property="og:image" content="{esc(og_url)}">',
                     '<meta property="og:image:width" content="1200">',
                     '<meta property="og:image:height" content="630">',
                     '<meta name="twitter:card" content="summary_large_image">']
        head += [
            '<meta name="theme-color" content="#F7F5EF">',
            f'<link rel="stylesheet" href="{prefix}static/style.css">',
            f'<link rel="icon" href="{prefix}static/favicon.svg" type="image/svg+xml">',
            f'<script type="application/ld+json">{ld}</script>',
            '</head>',
        ]
        header = (
            f'<header class="site"><a class="brand" href="{prefix if prefix else "./"}">{HEAD_SVG}<span>4분 110박자</span></a>'
            f'<div class="src">GenRank {esc(self.week)} 주 측정 · 출처 <a href="https://www.genrank.com/ko-kr/" target="_blank" rel="noopener">GenRank.com</a><br>국립중앙의료원 AED {esc(self.aed_date)} · <a href="{rel(prefix, "about/")}">계산 방법</a></div></header>'
        )
        footer = (
            '<footer>'
            f'<p>출처: GenRank.com (AI가 답한 횟수·순위 사실이며 품질 평가·추천·보증이 아닙니다. <a href="https://www.genrank.com/ko-kr/" target="_blank" rel="noopener">GenRank.com 열기</a>). '
            f'AED 위치·운영시간: 국립중앙의료원 전국 자동심장충격기(AED) 정보(data.go.kr 15000652) — <b>참고용이며 실제 운영과 다를 수 있습니다</b>. '
            '지도 좌표 © OpenStreetMap contributors (Nominatim, ODbL).</p>'
            '<p>응급 시 119 우선. 이 화면은 설치 위치 참고 정보이며 의학적 조언이 아닙니다.</p>'
            f'<p><a href="{prefix if prefix else "./"}">첫 화면</a> · <a href="{rel(prefix, "q/")}">질문 28개</a> · '
            f'<a href="{rel(prefix, "aed/none/")}">4분 밖 장소</a> · <a href="{rel(prefix, "about/")}">출처와 계산 방법</a></p>'
            '</footer>'
        )
        tail = ['<script src="' + prefix + 'static/places-index.js" defer></script>',
                '<script src="' + prefix + 'static/app.js" defer></script>']
        if scripts:
            tail.append(scripts)
        return "\n".join(head) + f'\n<body data-root="{prefix}" data-last-success="{esc(self.aed_date)}"{body_attrs}>\n<div class="wrap">\n' + \
            header + '\n<main id="state-slot">\n' + body + '\n</main>\n' + footer + '\n</div>\n' + "\n".join(tail) + '\n</body>\n</html>\n'

    # ---------- 조각
    def step_text(self, p: dict) -> tuple[str, str]:
        """(걸음 표시, 상태 클래스)"""
        if p["in4"]:
            return f'{p["nearest_steps"]}걸음', "ok"
        return f'가장 가까운 AED {p["nearest_steps"]}걸음 ({p["nearest_km"]}km)', "far"

    def fmt_min(self, steps: int) -> str:
        sec = int(round(steps / 120 * 60))
        m, s = divmod(sec, 60)
        if m <= 0:
            return f"{s}초"
        if s == 0:
            return f"{m}분"
        return f"{m}분 {s:02d}초"

    def short_hours(self, a: dict) -> str:
        if a.get("hours_24h"):
            return "24시간 등록"
        ht = a.get("hours_text", "")
        if not ht or ht == "운영시간 정보 없음":
            return "운영시간 정보 없음"
        return "운영시간 등록값 참고"

    def place_row(self, p: dict, prefix: str) -> str:
        st, cls = self.step_text(p)
        first_q = p["questions"][0] if p["questions"] else None
        q_link = (f' · <a href="{genrank_q(first_q)}" target="_blank" rel="noopener">GenRank 질문</a>' if first_q else "")
        near = p["nearest"][0] if p["nearest"] else None
        org = near["org"] if near else ""
        return (
            f'<li><div class="row-head"><a class="row-name" href="{rel(prefix, f"p/{p["slug"]}/")}">{esc(p["name"])}</a>'
            f'<span class="row-steps {cls}">{esc(st)}</span></div>'
            f'<div class="row-meta">{esc(p["region"]["label"])} · 가장 가까운 AED {esc(org)} · 4분 안 AED {p["aed_within_4min"]}곳<br>'
            f'AI {self.M}곳이 <a href="{genrank_e(p["slug"])}" target="_blank" rel="noopener">GenRank 엔티티 {esc(p["slug"])}</a> 기준 답 {p["response_count"]}편에서 추천'
            f'{q_link} · {esc(self.week)} 주 측정</div></li>'
        )

    def aed_cards(self, p: dict) -> str:
        out = ['<ul class="aeds">']
        for a in p["nearest"]:
            tel = f' · <a class="link" href="tel:{esc(a["tel"])}">tel:{esc(a["tel"])}</a>' if a.get("tel") else ""
            out.append(
                '<li>'
                f'<div class="aed-org">{esc(a["org"])}</div>'
                f'<div class="aed-place">{esc(a["place"])} · {esc(a["address"])}</div>'
                f'<div class="aed-hours">운영시간: {esc(a["hours_text"])}</div>'
                f'<div><span class="aed-num">{a["steps"]}걸음</span> · 약 {esc(self.fmt_min(a["steps"]))} · 직선 {a["dist_m"]}m · 보행 보정 ×1.3 · 보폭 0.75m{tel}</div>'
                f'<div class="aed-hours">모델 {esc(a["model"])} · {esc(a["mfg"])} · 일련번호 {esc(a["serial"])}</div>'
                '</li>'
            )
        out.append("</ul>")
        out.append('<p class="small">가까운 순 3곳입니다. 운영시간은 국립중앙의료원 공공데이터에 <b>등록된 값</b>이며 실제 운영과 다를 수 있습니다.</p>')
        return "\n".join(out)

    def run_stage(self, p: dict) -> str:
        """110박자 스테이지. #start 버튼은 별도로 answer 영역에 둔다."""
        return f'''<section id="stage" aria-live="polite">
<div class="runbox" id="runbox">
<div class="pulserow">
<div class="pulse" id="pulse" aria-hidden="true">{PULSE_SVG}</div>
<div>
<div class="clock" id="clock">4:00</div>
<div class="mode" id="mode">가슴압박 참고 리듬 110회/분 · 손목 진동 + 소리</div>
</div>
</div>
<div class="stepnums"><span>남은 걸음</span><b id="steps">480</b><span id="beats">박자 0</span></div>
<div class="gauge" id="gauge" aria-hidden="true"></div>
<div class="arrival" id="arrival" role="status"></div>
<button id="tap" class="tap" type="button">화면을 두 번씩 탭<small>걸음을 세지 못하는 기기에서는 한 번 탭 = 1걸음</small></button>
<button id="stop" class="stop" type="button">멈추기</button>
</div>
<div id="done" role="alert">
<h2>4분이 지났습니다.<br>이제는 119가 먼저입니다.</h2>
<p>480걸음(4분)이 지났습니다. AED를 찾아 헤매기보다 119에 신고하고 주변 사람에게 AED와 구급차를 요청하세요.</p>
<a class="call119" href="tel:119">119 전화 걸기</a>
</div>
</section>'''

    def states_section(self, prefix: str) -> str:
        cur = prefix + enc_path("")
        links = {k: f'{cur}?state={k}' for k in ["error", "slow4", "slow8", "empty", "noaded", "done", "denied"]}
        near_km = self.P["stats"].get("max_km") or 1.2
        return f'''<section class="states" id="states">
<h2>오류·지연·폴백 화면</h2>
<p class="small">아래 링크를 누르면 같은 페이지가 해당 상태로 실제 동작한다 (<code>?state=error|slow4|slow8|empty|noaded|done|denied</code>).</p>
<details><summary>오류 — AED 목록을 받지 못했을 때</summary><p><span class="q">AED 목록을 받지 못했습니다. 지금은 119에 신고가 먼저입니다.</span></p><p>마지막 성공 자료: {esc(self.aed_date)} · [다시 받기] · <a class="link" href="{links["error"]}">이 상태로 보기</a></p></details>
<details><summary>4분 안 AED 0곳 (4분 밖 장소)</summary><p><span class="q">4분(480걸음) 안에 AED가 없습니다. 가장 가까운 기기는 {near_km}km — 그때는 119가 먼저입니다.</span></p><p>[119 전화 걸기] · <a class="link" href="{rel(prefix, "aed/none/")}">4분 밖 장소 목록</a> · <a class="link" href="{links["noaded"]}">이 상태로 보기</a></p></details>
<details><summary>느림 — 4초 / 8초</summary><p>4초: <span class="q">기기 목록을 불러오는 중입니다.</span> · <a class="link" href="{links["slow4"]}">보기</a></p><p>8초: <span class="q">연결이 느립니다. 저장한 목록으로 보여 드립니다.</span> · <a class="link" href="{links["slow8"]}">보기</a></p></details>
<details><summary>빈 결과</summary><p><span class="q">이번 주 AI가 추천한 이 지역의 장소가 없습니다.</span> · [질문 목록으로] · <a class="link" href="{links["empty"]}">보기</a></p></details>
<details><summary>위치 권한 거부</summary><p><span class="q">위치를 켜지 않아도 장소 이름으로 찾을 수 있습니다.</span> · [장소 검색] · <a class="link" href="{links["denied"]}">보기</a></p></details>
<details><summary>4분 경과</summary><p><span class="q">4분이 지났습니다. 이제는 119가 먼저입니다.</span> · [119 전화 걸기] · <a class="link" href="{links["done"]}">보기</a></p></details>
<details><summary>DeviceMotion 미지원·거부</summary><p><span class="q">이 기기에서는 걸음을 세지 못합니다. 화면을 두 번씩 탭하세요.</span></p></details>
<details><summary>새 주 미확정</summary><p><span class="q">{esc(self.week)} 주 측정 · 새 주 측정은 일요일 0시부터</span></p></details>
</section>'''

    def crumbs(self, prefix: str, items: list[tuple[str, str | None]]) -> str:
        parts = []
        for label, route in items:
            if route is None:
                parts.append(f"<span>{esc(label)}</span>")
            else:
                parts.append(f'<a href="{rel(prefix, route)}">{esc(label)}</a>')
        return '<nav class="crumb" aria-label="위치">' + " / ".join(parts) + "</nav>"

    # ---------- 페이지 쓰기
    def write_page(self, route: str, html_text: str, title: str, og_route: str, sitemap: bool = True):
        out = DIST / route / "index.html" if route else DIST / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html_text, encoding="utf-8")
        if sitemap:
            self.pages.append((route, title, og_route))

    # ================================================================ HOME
    def build_home(self):
        p = self.rep
        prefix = ""
        q1 = p["questions"][0] if p["questions"] else None
        qt = self.qindex_by_slug.get(q1, {}).get("text", "")
        st = p["nearest_steps"]
        near = p["nearest"][0]
        stats = self.P["stats"]
        meas = self.P["measurement"]
        cls = "state-ok" if p["in4"] else "state-far"
        warn = ""
        if not p["in4"]:
            warn = (f'<div class="warn"><b>4분(480걸음) 안에 AED가 없습니다.</b> 가장 가까운 기기는 {p["nearest_km"]}km — 그때는 119가 먼저입니다. '
                    f'<a href="{rel(prefix, "aed/none/")}">4분 밖 장소 {stats["over4"]}곳 보기</a></div>')
        quick = "".join(
            f'<li><a href="{rel(prefix, f"p/{x["slug"]}/")}">{esc(x["name"])} · {x["nearest_steps"]}걸음</a></li>'
            for x in self.P["places"][:8])
        theme_chips = "".join(
            f'<li><a href="{rel(prefix, f"c/{t["key"]}/")}">{esc(t["name"])} · {t["places_count"]}곳</a></li>'
            for t in self.P["themes"])
        body = f'''<section id="answer" class="answer {cls}">
<div class="eyebrow">AI {self.M}곳이 추천한 <a href="{genrank_q(q1) if q1 else "#"}" target="_blank" rel="noopener">질문 · {esc(qt)}</a> · {esc(self.week)} 주 측정</div>
<h1><a class="link" href="{rel(prefix, f"p/{p["slug"]}/")}">{esc(p["name"])}</a></h1>
<div class="bigsteps"><span class="num" id="stepsBig">{st}</span><span class="unit">걸음</span></div>
<p class="small">가장 가까운 AED까지 · 약 {esc(self.fmt_min(st))} · {esc(near["org"])} · {esc(self.short_hours(near))} · 우회 보정 1.3 · 보폭 0.75m</p>
{warn}
<div class="finding"><b>AI 답 {meas["responses_total"]}편 중 AED 언급 {meas["responses_aed_direct"]}편</b><br>GenRank {esc(self.week)} 주 측정: 국내 장소 추천 질문 {meas["questions_measured"]}개에 대한 AI 답 {meas["responses_total"]}편 중 AED(자동심장충격기·제세동기)를 말한 답 {meas["responses_aed_direct"]}편, 심폐소생술 {meas["responses_cpr"]}편, '응급'·'심장'·'119'·'병원'도 0편. <a class="link" href="{rel(prefix, "about/")}">계산 근거</a> · <a class="link" href="{genrank_q(q1) if q1 else "#"}" target="_blank" rel="noopener">GenRank 질문 원문</a> · <a class="link" href="{genrank_e(p["slug"])}" target="_blank" rel="noopener">GenRank 엔티티 {esc(p["name"])}</a></div>
<button id="start" class="primary" type="button" data-target-steps="{st}" data-target-name="{esc(near["org"])}">110박자 시작</button>
<div class="actions">
<button class="ghost" id="save-place" type="button">저장</button>
<button class="ghost" id="copy-link" type="button">링크 복사</button>
<a class="ghost" href="{rel(prefix, "p/" + p["slug"] + "/")}">이 장소 자세히</a>
</div>
<p class="fine">응급 시 119 우선. 이 화면은 설치 위치 참고 정보이며 의학적 조언이 아닙니다.</p>
</section>
{self.run_stage(p)}
<section class="search" id="search">
<h2>가까운 곳 검색</h2>
<label for="search-input">AI가 추천한 장소 {stats["places"]}곳 중 이름으로 찾기</label>
<input id="search-input" type="search" inputmode="search" autocomplete="off" placeholder="예: 북한산, 해운대, 경복궁">
<ul id="search-results" class="results"></ul>
<p class="small">장소를 고르면 그곳에서 가장 가까운 AED까지 몇 걸음인지, 4분(480걸음) 안에 닿는지 보여 줍니다.</p>
</section>
<section id="saved" hidden>
<h2>저장한 장소</h2>
<ul id="saved-list" class="results"></ul>
<p class="small">첫 화면이나 장소 페이지의 [저장]을 누른 곳을 이 기기에만 기억합니다(서버 전송 없음).</p>
</section>
<section id="quick">
<h2>대표 장소 바로가기</h2>
<ul class="chips">{quick}</ul>
<p class="small"><a class="link" href="{rel(prefix, "q/")}">질문 28개 전체</a> · <a class="link" href="{rel(prefix, "aed/none/")}">4분 안에 AED가 없는 {stats["over4"]}곳</a> · <a class="link" href="{rel(prefix, "about/")}">출처와 계산 방법</a></p>
</section>
<section id="themes">
<h2>테마별로 보기</h2>
<ul class="chips">{theme_chips}</ul>
</section>
<section id="gap">
<h2>4분 밖 사각지대</h2>
<p>AI {self.M}곳이 추천한 장소 {stats["places"]}곳 중 <b>{stats["in4"]}곳</b>은 4분(480걸음) 안에 AED가 있고, <b>{stats["over4"]}곳</b>은 없습니다. 가장 먼 곳은 가장 가까운 AED가 {stats["max_km"]}km 걸어야 합니다. <a class="link" href="{rel(prefix, "aed/none/")}">사각지대 {stats["over4"]}곳 보기</a></p>
<p class="small">GenRank {esc(self.week)} 주 측정 · <a class="link" href="{genrank_c("places-travel")}" target="_blank" rel="noopener">GenRank 카테고리 places-travel</a> · <a class="link" href="{genrank_c("places-cultural")}" target="_blank" rel="noopener">places-cultural</a> · <a class="link" href="{genrank_q(q1) if q1 else "#"}" target="_blank" rel="noopener">GenRank 질문 원문</a><br>4분 = 480걸음 × 보폭 0.75m = 360m 보행(우회 보정 ×1.3) = 직선 {self.P["params"]["four_min_straight_m"]}m. AED 등록 {self.P["aed_snapshot"]["totalCount"]:,}건 중 24시간 등록 {self.P["aed_snapshot"]["hours_24h_count"]:,}건({round(self.P["aed_snapshot"]["hours_24h_ratio"] * 100, 1)}%).</p>
</section>
{self.states_section(prefix)}'''
        title = "4분 110박자 — AI가 추천한 곳, 가장 가까운 자동심장충격기까지"
        desc = (f"AI {self.M}곳이 추천한 국내 장소 {stats['places']}곳. 그곳에서 심정지가 오면 4분(480걸음) 안에 뛰어갈 AED는 어디인지 "
                f"110박자 메트로놈과 함께 보여 줍니다. GenRank {self.week} 주 측정 AI 답 {meas['responses_total']}편 중 AED 언급 {meas['responses_aed_direct']}편.")
        ld = {
            "@context": "https://schema.org", "@type": "WebSite",
            "name": "4분 110박자", "url": site_url(""), "inLanguage": "ko",
            "description": desc,
            "about": {"@type": "Thing", "name": "자동심장충격기(AED) 설치 위치"},
        }
        og_route = "og/home.png"
        self.og_queue.append(dict(route=og_route, kicker="첫 화면", title="AI 답 168편 중 AED 언급 0편".replace("168", str(meas["responses_total"])).replace(" 0편", f" {meas['responses_aed_direct']}편"),
                                  stat="4:00 · 480걸음 · 110박자", stat_color="#0E7A52",
                                  sub="AI가 추천한 그곳, 심정지가 오면 가장 가까운 자동심장충격기까지",
                                  foot=f"GenRank.com {self.week} 주 측정 · 국립중앙의료원 AED · 응급 시 119 우선"))
        self.write_page("", self.layout("", title, desc, og_route, ld, body, body_attrs=f' data-place="{esc(p["slug"])}"'), title, og_route)

    # ================================================================ PLACE
    def build_place(self, p: dict):
        route = f'p/{p["slug"]}/'
        prefix = "../" * depth_of(route)
        near = p["nearest"][0]
        st = p["nearest_steps"]
        cls = "state-ok" if p["in4"] else "state-far"
        q1 = p["questions"][0] if p["questions"] else None
        qt = self.qindex_by_slug.get(q1, {}).get("text", "")
        if p["in4"]:
            answer_line = f'가장 가까운 AED까지 <b>{st}걸음</b> · 약 {esc(self.fmt_min(st))} · 직선 {p["nearest_dist_m"]}m · 보행 보정 ×1.3 · 보폭 0.75m'
            warn = ""
            title = f'{p["name"]}, AED {st}걸음 — 4분 110박자'
        else:
            answer_line = f'4분(480걸음) 밖 · 가장 가까운 AED까지 <b>{st}걸음</b> ({p["nearest_km"]}km) · 약 {esc(self.fmt_min(st))}'
            warn = (f'<div class="warn"><b>4분(480걸음) 안에 AED가 없습니다.</b> 가장 가까운 기기는 {p["nearest_km"]}km — 그때는 119가 먼저입니다. '
                    f'<a href="tel:119">119 전화 걸기</a> · <a class="link" href="{rel(prefix, "aed/none/")}">4분 밖 장소 목록</a></div>')
            title = f'{p["name"]}, 가장 가까운 AED {st}걸음({p["nearest_km"]}km) — 4분 110박자'
        desc = (f'AI {self.M}곳이 추천한 {p["name"]}에서 가장 가까운 자동심장충격기({near["org"]}, {self.short_hours(near)})까지 {st}걸음. '
                f'이 장소를 권한 답 {p["response_count"]}편 중 AED를 말한 답 0편. {self.week} 주 측정.')
        q_links = "".join(
            f'<li><a class="link" href="{genrank_q(qs)}" target="_blank" rel="noopener">{esc(self.qindex_by_slug.get(qs, {}).get("text", qs))}</a> '
            f'· <a href="{rel(prefix, f"q/{qs}/")}">이 질문의 장소들</a> · 답 {self.qaudit_by_slug(qs)["responses_ok"]}편 중 AED 0편 ({esc(self.week)} 주 측정)</li>'
            for qs in p["questions"])
        theme_links = " · ".join(
            f'<a class="link" href="{rel(prefix, "c/" + t["key"] + "/")}">{esc(t["name"])}</a>'
            for t in self.P["themes"] if t["name"] in p["themes"])
        # 같은 질문의 다른 장소 3곳 + 같은 지역 다른 장소
        others = [self.by_slug[s] for s in (self.q_by_slug[q1]["places"] if q1 else []) if s != p["slug"]][:3]
        same_region = [self.by_slug[s] for s in next((r["places"] for r in self.P["regions"] if r["slug"] == p["region"]["slug"]), []) if s != p["slug"]][:5]
        other_html = "".join(self.place_row(x, prefix) for x in others)
        region_html = "".join(self.place_row(x, prefix) for x in same_region)
        o4 = p["aed_within_4min"]
        body = f'''{self.crumbs(prefix, [("첫 화면", ""), (p["region"]["label"], "r/" + p["region"]["slug"] + "/"), (p["name"], None)])}
<section id="answer" class="answer {cls}">
<div class="eyebrow">AI {self.M}곳이 추천한 <a href="{genrank_q(q1) if q1 else "#"}" target="_blank" rel="noopener">질문 · {esc(qt)}</a> · <a href="{genrank_e(p["slug"])}" target="_blank" rel="noopener">GenRank 엔티티 {esc(p["slug"])}</a> · {esc(self.week)} 주 측정</div>
<h1>{esc(p["name"])}</h1>
<div class="bigsteps"><span class="num" id="stepsBig">{st}</span><span class="unit">걸음</span></div>
<p class="small">{answer_line}</p>
<div class="finding">이 장소를 권한 답 {p["response_count"]}편 중 <b>AED를 말한 답 0편</b> <span class="small">(GenRank {esc(self.week)} 주 측정 · 전체 {self.P["measurement"]["responses_total"]}편 중 AED {self.P["measurement"]["responses_aed_direct"]}편)</span><br>
4분(480걸음) 안 AED <b>{o4}곳</b> · 8분 안 {p["aed_within_8min"]}곳 · 가장 가까운 AED 운영시간: {esc(self.short_hours(near))}</div>
{warn}
<button id="start" class="primary" type="button" data-target-steps="{st}" data-target-name="{esc(near["org"])}">110박자 시작</button>
<div class="actions">
<button class="ghost" id="save-place" type="button">저장</button>
<button class="ghost" id="copy-link" type="button">링크 복사</button>
<a class="ghost" href="tel:119">119 전화</a>
</div>
<p class="fine">응급 시 119 우선. 이 화면은 설치 위치 참고 정보이며 의학적 조언이 아닙니다.</p>
</section>
{self.run_stage(p)}
<section id="aed-list">
<h2>가까운 AED {len(p["nearest"])}곳</h2>
{self.aed_cards(p)}
</section>
<section id="ai-context">
<h2>AI는 이곳을 이렇게 추천했다</h2>
<p>이 장소는 AI {self.M}곳이 답 <b>{p["response_count"]}편</b>에서 추천했고, 질문 <b>{p["question_count"]}개</b>에 등장했습니다. <a href="{genrank_e(p["slug"])}" target="_blank" rel="noopener">GenRank 엔티티 {esc(p["slug"])}</a> · {esc(self.week)} 주 측정 · methodology {esc(self.P.get("methodology_version", ""))}.</p>
<p class="small">이 장소가 등장한 질문 {p["question_count"]}개:</p>
<ul class="rows">{q_links}</ul>
<p class="small">이번 주 측정 168편 중 AED·심폐소생술을 말한 답은 0편입니다. 테마: {theme_links}</p>
</section>
<section id="nearby">
<h2>같은 질문의 다른 장소</h2>
<ul class="rows">{other_html or '<li class="small">이 질문에서 좌표를 확보한 다른 장소가 없습니다.</li>'}</ul>
<p class="small"><a class="link" href="{rel(prefix, "q/" + (q1 or "") + "/")}">질문 페이지로</a></p>
</section>
<section id="same-region">
<h2>{esc(p["region"]["label"])}의 다른 추천 장소</h2>
<ul class="rows">{region_html or '<li class="small">이 지역에서 좌표를 확보한 다른 장소가 없습니다.</li>'}</ul>
<p class="small"><a class="link" href="{rel(prefix, "r/" + p["region"]["slug"] + "/")}">{esc(p["region"]["label"])} 지역 페이지</a></p>
</section>
<p class="fine">AED 위치·운영시간은 국립중앙의료원 공공데이터(data.go.kr 15000652) 참고 정보이며 실제와 다를 수 있습니다. 장소 좌표: OpenStreetMap Nominatim. 응급 시 119 우선.</p>'''
        faq_q = f'{p["name"]}에서 가장 가까운 AED는 어디인가?'
        if p["in4"]:
            faq_a = (f'가장 가까운 자동심장충격기(AED)는 {near["org"]}({near["place"]})이며 직선 {p["nearest_dist_m"]}m, 보행 보정 1.3배로 약 {st}걸음({self.fmt_min(st)})입니다. '
                     f'운영시간은 {near["hours_text"]}로 등록되어 있습니다. 4분(480걸음) 안 AED는 {o4}곳입니다.')
        else:
            faq_a = (f'4분(480걸음) 안에는 AED가 없습니다. 가장 가까운 기기는 {near["org"]}({near["place"]})으로 직선 {p["nearest_dist_m"]}m, 약 {st}걸음({p["nearest_km"]}km)입니다. '
                     f'그때는 119가 먼저입니다. 운영시간은 {near["hours_text"]}로 등록되어 있습니다.')
        ld = [
            {"@context": "https://schema.org", "@type": "Place", "name": p["name"],
             "url": site_url(route), "geo": {"@type": "GeoCoordinates", "latitude": p["lat"], "longitude": p["lon"]},
             "address": {"@type": "PostalAddress", "streetAddress": p["display_name"], "addressCountry": "KR"},
             "containedInPlace": {"@type": "Place", "name": p["region"]["label"]}},
            {"@context": "https://schema.org", "@type": "FAQPage",
             "mainEntity": [{"@type": "Question", "name": faq_q, "acceptedAnswer": {"@type": "Answer", "text": faq_a}}]},
        ]
        og_rel = f'og/p/{p["slug"]}.png'
        stat = f'{st}걸음' if p["in4"] else f'4분 초과 · {st}걸음'
        self.og_queue.append(dict(route=og_rel, kicker=p["region"]["label"], title=p["name"], stat=stat,
                                  stat_color="#0E7A52" if p["in4"] else "#151515",
                                  sub=f'{near["org"]} · {self.short_hours(near)}',
                                  foot=f'AI {self.M}곳 추천 · GenRank.com {self.week} 주 측정 · 4분=480걸음'))
        self.write_page(route, self.layout(route, title, desc, og_rel, ld, body, body_attrs=f' data-place="{esc(p["slug"])}"'), title, og_rel)

    def qaudit_by_slug(self, slug: str) -> dict:
        if not hasattr(self, "_qa"):
            self._qa = {q["slug"]: q for q in self.A["questions"]}
        return self._qa.get(slug, {"responses_ok": 0, "aed_direct": 0})

    # ================================================================ QUESTION
    def build_question(self, q: dict):
        route = f'q/{q["slug"]}/'
        prefix = "../" * depth_of(route)
        theme = next((t for t in self.P["themes"] if t["name"] == q["theme"]), None)
        ps = [self.by_slug[s] for s in q["places"]]
        rows = "".join(self.place_row(p, prefix) for p in ps)
        title = f'{q["text"]} — AI 답 {q["responses_ok"]}편 중 AED 0편 | 4분 110박자'
        desc = (f'GenRank {self.week} 주 측정: 이 질문에 AI 6곳이 답한 {q["responses_ok"]}편 중 AED·심폐소생술을 말한 답 0편. '
                f'추천 장소 {q["places_count"]}곳 중 4분(480걸음) 안에 AED가 있는 곳 {q["in4_count"]}곳.')
        body = f'''{self.crumbs(prefix, [("첫 화면", ""), ("질문 목록", "q/"), (q["text"], None)])}
<section>
<div class="eyebrow">{esc(q["theme"])} · <a href="{genrank_q(q["slug"])}" target="_blank" rel="noopener">GenRank 질문 {esc(q["slug"])}</a> · {esc(self.week)} 주 측정</div>
<h1>{esc(q["text"])}</h1>
<div class="finding">이 질문에 AI {self.M}곳이 답한 <b>{q["responses_ok"]}편</b> 중 <b>AED·심폐소생술을 말한 답 0편</b> <span class="small">(GenRank {esc(self.week)} 주 측정 · 심정지·119·응급실 언급도 0편)</span></div>
<dl class="stats">
<dt>추천 장소(좌표 확보)</dt><dd>{q["places_count"]}곳</dd>
<dt>4분(480걸음) 안 AED 있음</dt><dd>{q["in4_count"]}곳</dd>
<dt>4분 밖</dt><dd>{q["places_count"] - q["in4_count"]}곳</dd>
<dt>AI가 답한 전체 엔티티</dt><dd>{q["entities_total"]}개</dd>
</dl>
<p class="small">같은 측정 주 국내 장소 질문 {self.P["measurement"]["questions_measured"]}개·AI 답 {self.P["measurement"]["responses_total"]}편 전체에서 AED를 말한 답은 {self.P["measurement"]["responses_aed_direct"]}편입니다. <a class="link" href="{rel(prefix, "about/")}">계산 근거</a></p>
</section>
<section id="places">
<h2>이 질문이 추천한 장소, 가까운 AED 순</h2>
<ul class="rows">{rows or '<li class="small">이 질문에서 좌표를 확보한 추천 장소가 없습니다. <a class="link" href="' + rel(prefix, "aed/none/") + '">좌표를 못 찾은 장소 목록</a></li>'}</ul>
</section>
<section id="links">
<h2>이어서 보기</h2>
<ul class="chips">
{f'<li><a href="{rel(prefix, "c/" + theme["key"] + "/")}">{esc(theme["name"])} 테마</a></li>' if theme else ''}
<li><a href="{rel(prefix, "q/")}">질문 28개 목록</a></li>
<li><a href="{rel(prefix, "aed/none/")}">4분 밖 장소 목록</a></li>
</ul>
<p class="small">카테고리: {' · '.join(f'<a class="link" href="{genrank_c(c)}" target="_blank" rel="noopener">GenRank {esc(c)}</a>' for c in q.get("categories", []))}</p>
</section>'''
        ld = [
            {"@context": "https://schema.org", "@type": "FAQPage",
             "mainEntity": [{"@type": "Question", "name": q["text"],
                             "acceptedAnswer": {"@type": "Answer", "text": f'GenRank {self.week} 주 측정에서 이 질문에 AI 6곳이 답한 {q["responses_ok"]}편 중 AED·심폐소생술을 말한 답은 0편입니다. 추천 장소 {q["places_count"]}곳 중 4분(480걸음) 안에 AED가 있는 곳은 {q["in4_count"]}곳입니다.'}}]},
            {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": site_url(route),
             "isPartOf": {"@type": "WebSite", "name": "4분 110박자", "url": site_url("")}},
        ]
        og_rel = f'og/q/{q["slug"]}.png'
        self.og_queue.append(dict(route=og_rel, kicker=f'질문 · {q["theme"]}', title=q["text"],
                                  stat=f'AI 답 {q["responses_ok"]}편 중 AED 0편', stat_color="#0E7A52",
                                  sub=f'추천 장소 {q["places_count"]}곳 중 4분(480걸음) 안 AED {q["in4_count"]}곳',
                                  foot=f'GenRank.com {self.week} 주 측정 · 질문 {q["slug"]}'))
        self.write_page(route, self.layout(route, title, desc, og_rel, ld, body), title, og_rel)

    def build_q_index(self):
        route = "q/"
        prefix = "../"
        rows = []
        for q in self.P["questions"]:
            rows.append(f'<li><div class="row-head"><a class="row-name" href="{rel(prefix, f"q/{q["slug"]}/")}">{esc(q["text"])}</a>'
                        f'<span class="row-steps ok">{q["in4_count"]}/{q["places_count"]}</span></div>'
                        f'<div class="row-meta">{esc(q["theme"])} · AI {self.M}곳 답 {q["responses_ok"]}편 중 AED 0편 · '
                        f'<a href="{genrank_q(q["slug"])}" target="_blank" rel="noopener">GenRank 질문</a> · {esc(self.week)} 주 측정</div></li>')
        unmeasured = self.A.get("unmeasured_active_questions", [])
        um = "".join(f'<li>{esc(u["theme"])} — {esc(u["slug"])} (이번 주 측정 없음)</li>' for u in unmeasured)
        body = f'''{self.crumbs(prefix, [("첫 화면", ""), ("질문 목록", None)])}
<h1>질문 28개 — AI는 어디를 추천했나</h1>
<p>GenRank {esc(self.week)} 주 측정에서 국내 장소 추천 질문 <b>{len(self.P["questions"])}개</b>가 측정됐고, AI {self.M}곳이 답한 <b>{self.P["measurement"]["responses_total"]}편</b> 중 AED를 말한 답은 <b>{self.P["measurement"]["responses_aed_direct"]}편</b>입니다. 질문마다 추천 장소를 가장 가까운 AED까지 걸음 순으로 늘어놓았습니다.</p>
<ul class="rows">{''.join(rows)}</ul>
<h2>이번 주 측정이 없는 질문 {len(unmeasured)}개</h2>
<ul class="rows">{um}</ul>
<p class="small">출처: GenRank.com API v2 · 0편 계산 규칙은 <a class="link" href="{rel(prefix, "about/")}">출처와 계산 방법</a>.</p>'''
        title = f'질문 {len(self.P["questions"])}개 — AI 답 {self.P["measurement"]["responses_total"]}편 중 AED {self.P["measurement"]["responses_aed_direct"]}편 | 4분 110박자'
        desc = f'GenRank {self.week} 주 측정 국내 장소 추천 질문 {len(self.P["questions"])}개 목록. 질문마다 AI 답 6편 중 AED 언급 0편과 추천 장소의 4분(480걸음) 안 AED 개수.'
        ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": site_url(route),
              "isPartOf": {"@type": "WebSite", "name": "4분 110박자", "url": site_url("")}}
        og_rel = "og/q-index.png"
        self.og_queue.append(dict(route=og_rel, kicker="질문 목록", title="질문 28개 — AI 답 168편 중 AED 0편"
                                  .replace("28", str(len(self.P["questions"]))).replace("168", str(self.P["measurement"]["responses_total"])).replace(" 0편", f" {self.P['measurement']['responses_aed_direct']}편"),
                                  stat=f'4분 안 AED 있는 곳 {sum(q["in4_count"] for q in self.P["questions"])}곳', stat_color="#0E7A52",
                                  sub="질문마다 추천 장소를 가까운 AED 순으로", foot=f"GenRank.com {self.week} 주 측정"))
        self.write_page(route, self.layout(route, title, desc, og_rel, ld, body), title, og_rel)

    # ================================================================ THEME
    def build_theme(self, t: dict):
        route = f'c/{t["key"]}/'
        prefix = "../" * depth_of(route)
        ps = [self.by_slug[s] for s in t["places"]]
        qrows = []
        for q in t["questions"]:
            if q["measured"]:
                qrows.append(f'<li><a class="row-name" href="{rel(prefix, "q/" + q["slug"] + "/")}">{esc(q["text"])}</a>'
                             f'<div class="row-meta">AI {self.M}곳 답 {q["responses_ok"]}편 중 AED 0편 · '
                             f'<a href="{genrank_q(q["slug"])}" target="_blank" rel="noopener">GenRank 질문</a> · {esc(self.week)} 주 측정</div></li>')
            else:
                qrows.append(f'<li><span class="row-name">{esc(q["text"])}</span><div class="row-meta">이번 주 측정 없음 (GenRank 질문 {esc(q["slug"])})</div></li>')
        rows = "".join(self.place_row(p, prefix) for p in ps)
        title = f'{t["name"]} — AI 추천 장소 {t["places_count"]}곳의 AED 걸음 거리 | 4분 110박자'
        desc = (f'GenRank {self.week} 주 측정 {t["name"]} 질문 {len(t["questions"])}개·AI 답에서 추천된 장소 {t["places_count"]}곳 중 '
                f'4분(480걸음) 안에 AED가 있는 곳 {t["in4_count"]}곳. 가장 가까운 AED까지 걸음 수와 운영시간.')
        body = f'''{self.crumbs(prefix, [("첫 화면", ""), ("테마", None), (t["name"], None)])}
<div class="eyebrow"><a href="{genrank_c(t["category_key"])}" target="_blank" rel="noopener">GenRank 카테고리 {esc(t["category_key"])}</a> · {esc(self.week)} 주 측정</div>
<h1>{esc(t["name"])} — AI 추천 장소 {t["places_count"]}곳</h1>
<div class="finding">질문 {len(t["questions"])}개 중 측정 {sum(1 for q in t["questions"] if q["measured"])}개 · 추천 장소 {t["places_count"]}곳 중 <b>4분(480걸음) 안 AED {t["in4_count"]}곳</b> · 4분 밖 {t["places_count"] - t["in4_count"]}곳 <span class="small">(GenRank {esc(self.week)} 주 측정)</span></div>
<h2>이 테마의 질문</h2>
<ul class="rows">{''.join(qrows)}</ul>
<h2>추천 장소, 가까운 AED 순</h2>
<ul class="rows">{rows or '<li class="small">이 테마에서 좌표를 확보한 추천 장소가 없습니다.</li>'}</ul>'''
        ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title,
              "description": desc, "url": site_url(route),
              "isPartOf": {"@type": "WebSite", "name": "4분 110박자", "url": site_url("")}}
        og_rel = f'og/c/{t["key"]}.png'
        self.og_queue.append(dict(route=og_rel, kicker=f'테마 · {t["name"]}', title=t["name"],
                                  stat=f'4분 안 AED {t["in4_count"]}/{t["places_count"]}곳', stat_color="#0E7A52",
                                  sub=f'질문 {len(t["questions"])}개 · AI 추천 장소 {t["places_count"]}곳',
                                  foot=f'GenRank.com {self.week} 주 측정 · {t["category_key"]}'))
        self.write_page(route, self.layout(route, title, desc, og_rel, ld, body), title, og_rel)

    # ================================================================ REGION
    def build_region(self, r: dict):
        route = f'r/{r["slug"]}/'
        prefix = "../" * depth_of(route)
        ps = [self.by_slug[s] for s in r["places"]]
        ps_sorted = sorted(ps, key=lambda p: (p["nearest_steps"] if p["nearest_steps"] is not None else 10**9, -p["score"]))
        rows = "".join(self.place_row(p, prefix) for p in ps_sorted)
        title = f'{r["label"]} — AI 추천 장소 {r["places_count"]}곳 중 4분 안 AED {r["in4_count"]}곳 | 4분 110박자'
        desc = (f'GenRank {self.week} 주 측정 기준 {r["label"]}의 AI 추천 장소 {r["places_count"]}곳 중 4분(480걸음) 안에 AED가 있는 곳 {r["in4_count"]}곳, '
                f'4분 밖 {r["places_count"] - r["in4_count"]}곳. 가까운 AED까지 걸음 수와 운영시간.')
        body = f'''{self.crumbs(prefix, [("첫 화면", ""), ("지역", None), (r["label"], None)])}
<h1>{esc(r["label"])} — AI 추천 장소 {r["places_count"]}곳</h1>
<div class="finding">이 지역 AI 추천 장소 {r["places_count"]}곳 중 <b>4분(480걸음) 안 AED {r["in4_count"]}곳</b> · 4분 밖 {r["places_count"] - r["in4_count"]}곳 <span class="small">(GenRank {esc(self.week)} 주 측정 · 좌표 확보 장소 기준)</span></div>
<ul class="rows">{rows or '<li class="small">이번 주 AI가 추천한 이 지역의 장소가 없습니다.</li>'}</ul>
<p class="small"><a class="link" href="{rel(prefix, "aed/none/")}">4분 밖 장소 목록</a> · <a class="link" href="{rel(prefix, "about/")}">계산 방법</a></p>'''
        ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
              "url": site_url(route), "isPartOf": {"@type": "WebSite", "name": "4분 110박자", "url": site_url("")}}
        og_rel = f'og/r/{r["slug"]}.png'
        self.og_queue.append(dict(route=og_rel, kicker="지역", title=r["label"],
                                  stat=f'4분 안 AED {r["in4_count"]}곳', stat_color="#0E7A52",
                                  sub=f'AI 추천 장소 {r["places_count"]}곳 중',
                                  foot=f'GenRank.com {self.week} 주 측정 · 4분=480걸음'))
        self.write_page(route, self.layout(route, title, desc, og_rel, ld, body), title, og_rel)

    def build_broad(self, b: dict):
        route = f'r/{b["slug"]}/'
        prefix = "../" * depth_of(route)
        ps = [self.by_slug[s] for s in b["places"]]
        ps_sorted = sorted(ps, key=lambda p: (p["nearest_steps"] if p["nearest_steps"] is not None else 10**9, -p["score"]))
        rows = "".join(self.place_row(p, prefix) for p in ps_sorted)
        title = f'{b["label"]} — AI 추천 장소 {b["places_count"]}곳 중 4분 안 AED {b["in4_count"]}곳 | 4분 110박자'
        if b["places_count"] == 0:
            title = f'{b["label"]} — AI가 추천한 지역, 4분 안 AED 확인 {b["places_count"]}곳 | 4분 110박자'
        desc = (f'GenRank {self.week} 주 측정에서 AI 6곳이 답 {b["response_count"]}편·질문 {b["question_count"]}개로 "{b["name"]}"를 추천. '
                f'이 지역 AI 추천 장소 {b["places_count"]}곳 중 4분(480걸음) 안 AED {b["in4_count"]}곳.')
        qlinks = " · ".join(f'<a class="link" href="{genrank_q(qs)}" target="_blank" rel="noopener">{esc(self.qindex_by_slug.get(qs, {}).get("text", qs))}</a>' for qs in b["questions"])
        body = f'''{self.crumbs(prefix, [("첫 화면", ""), ("지역", None), (b["label"], None)])}
<div class="eyebrow">광역 행정명 엔티티 · <a href="{b["entity_url"]}" target="_blank" rel="noopener">GenRank 엔티티 {esc(b["slug"])}</a> · {esc(self.week)} 주 측정</div>
<h1>{esc(b["label"])}</h1>
<div class="finding">AI {self.M}곳이 <b>질문 {b["question_count"]}개·답 {b["response_count"]}편</b>에서 "{esc(b["name"])}"를 추천했습니다. <span class="small">(GenRank {esc(self.week)} 주 측정)</span><br>
이 지역의 AI 추천 장소 {b["places_count"]}곳 중 <b>4분(480걸음) 안 AED {b["in4_count"]}곳</b> · 4분 밖 {b["places_count"] - b["in4_count"]}곳</div>
<p class="small">등장 질문: {qlinks}</p>
<h2>이 지역의 추천 장소</h2>
<ul class="rows">{rows or '<li class="small">이번 주 AI가 추천한 이 지역의 장소가 없습니다.</li>'}</ul>
<p class="small">"{esc(b["name"])}"처럼 지역 이름만 있는 추천은 장소 하나로 좌표를 찍지 않고 이 지역 페이지로 모았습니다. <a class="link" href="{rel(prefix, "about/")}">선정 기준</a></p>'''
        ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
              "url": site_url(route), "isPartOf": {"@type": "WebSite", "name": "4분 110박자", "url": site_url("")}}
        og_rel = f'og/r/{b["slug"]}.png'
        self.og_queue.append(dict(route=og_rel, kicker="광역 지역", title=b["label"],
                                  stat=f'4분 안 AED {b["in4_count"]}곳', stat_color="#0E7A52",
                                  sub=f'AI 추천 장소 {b["places_count"]}곳 · 질문 {b["question_count"]}개·답 {b["response_count"]}편',
                                  foot=f'GenRank.com {self.week} 주 측정 · 4분=480걸음'))
        self.write_page(route, self.layout(route, title, desc, og_rel, ld, body), title, og_rel)

    # ================================================================ AED NONE
    def build_none(self):
        route = "aed/none/"
        prefix = "../" * depth_of(route)
        P = self.P
        over = sorted([p for p in P["places"] if not p["in4"]], key=lambda p: -(p["nearest_steps"] or 0))
        rows = []
        for p in over:
            near = p["nearest"][0]
            rows.append(
                f'<li><div class="row-head"><a class="row-name" href="{rel(prefix, f"p/{p["slug"]}/")}">{esc(p["name"])}</a>'
                f'<span class="row-steps far">{p["nearest_steps"]}걸음 · {p["nearest_km"]}km</span></div>'
                f'<div class="row-meta">{esc(p["region"]["label"])} · 가장 가까운 AED {esc(near["org"])} · 운영시간 {esc(near["hours_text"])}<br>'
                f'AI {self.M}곳이 <a href="{genrank_e(p["slug"])}" target="_blank" rel="noopener">GenRank 엔티티 {esc(p["slug"])}</a> 기준 답 {p["response_count"]}편에서 추천 · {esc(self.week)} 주 측정</div></li>')
        hours_unknown = [p for p in P["places"] if p["hours_unknown"]]
        not24 = [p for p in P["places"] if p["in4"] and not (p["nearest"] and p["nearest"][0]["hours_24h"])]
        nr = P.get("no_result_entities", [])
        nr_rows = "".join(
            f'<li>{esc(x["name"])} <span class="small">— 후보 순위 {x["rank"]} · 질문 {x["question_count"]}개·답 {x["response_count"]}편 · '
            f'<a href="{genrank_e(x["slug"])}" target="_blank" rel="noopener">GenRank 엔티티 {esc(x["slug"])}</a> · {esc(self.week)} 주 측정</span></li>'
            for x in nr[:80])
        hu_rows = "".join(
            f'<li><a class="row-name" href="{rel(prefix, f"p/{p["slug"]}/")}">{esc(p["name"])}</a> <span class="small">— 가장 가까운 AED {esc(p["nearest"][0]["org"])} · 운영시간 {esc(p["nearest"][0]["hours_text"])}</span></li>'
            for p in hours_unknown)
        n24_rows = "".join(
            f'<li><a class="row-name" href="{rel(prefix, f"p/{p["slug"]}/")}">{esc(p["name"])}</a> <span class="small">— {p["nearest_steps"]}걸음 · {esc(p["nearest"][0]["org"])} · {esc(p["nearest"][0]["hours_text"])}</span></li>'
            for p in not24)
        stats = P["stats"]
        title = f'AI 추천 장소 {len(over)}곳, 4분 안에 AED가 없다 — 4분 110박자'
        desc = (f'AI 6곳이 추천한 국내 장소 {stats["places"]}곳 중 {len(over)}곳은 4분(480걸음) 안에 AED가 없다. 가장 가까운 AED까지 걸음·거리·운영시간과 '
                f'좌표를 찾지 못해 확인하지 못한 장소 {len(nr)}곳을 정직하게 적었다. GenRank {self.week} 주 측정.')
        body = f'''{self.crumbs(prefix, [("첫 화면", ""), ("4분 밖 사각지대", None)])}
<h1>4분(480걸음) 안에 AED가 없는 AI 추천 장소 {len(over)}곳</h1>
<div class="finding"><b>4분(480걸음) 안에 AED가 없습니다.</b> AI {self.M}곳이 추천한 장소 {stats["places"]}곳 중 {len(over)}곳({round(len(over) / stats["places"] * 100, 1)}%)이 그렇습니다. 가장 가까운 기기까지 {stats["max_km"]}km인 곳도 있습니다 — 그때는 119가 먼저입니다. <span class="small">GenRank {esc(self.week)} 주 측정 · 국립중앙의료원 AED {esc(self.aed_date)} 자료</span></div>
<p class="small">4분 = 480걸음 × 0.75m = 360m 보행(우회 보정 ×1.3) = 직선 {P["params"]["four_min_straight_m"]}m. 아래는 가장 먼 곳부터입니다.</p>
<h2>4분 밖 장소 {len(over)}곳</h2>
<ul class="rows">{''.join(rows) or '<li class="small">4분 밖 장소가 없습니다.</li>'}</ul>
<h2>4분 안 AED는 있지만 운영시간 정보가 없는 곳 {len(hours_unknown)}곳</h2>
<p class="small">가장 가까운 AED의 운영시간 필드가 비어 있는 곳입니다(공공데이터 등록값 기준).</p>
<ul class="rows">{hu_rows or '<li class="small">없습니다.</li>'}</ul>
<h2>4분 안 AED는 있지만 가장 가까운 AED가 24시간 등록이 아닌 곳 {len(not24)}곳</h2>
<p class="small">"24시간 등록"은 월~일·공휴일 시작 0000·종료 2400(또는 2359)으로 등록된 경우입니다. 등록값이며 실제 운영과 다를 수 있습니다.</p>
<ul class="rows">{n24_rows or '<li class="small">없습니다.</li>'}</ul>
<h2>좌표를 찾지 못해 확인하지 못한 AI 추천 장소 {len(nr)}곳</h2>
<p class="small">OSM Nominatim(대한민국 한정)에서 좌표를 찾지 못한 엔티티입니다(해외 관광지·행사·복합 유산 포함). 장소 페이지를 만들지 않고 이름과 GenRank 링크만 남깁니다. 상위 {min(80, len(nr))}곳.</p>
<ul class="rows">{nr_rows or '<li class="small">없습니다.</li>'}</ul>
<p class="small">출처: <a class="link" href="{rel(prefix, "about/")}">계산 방법과 한계</a> · GenRank.com {esc(self.week)} 주 측정 · 국립중앙의료원 전국 자동심장충격기 정보(data.go.kr 15000652).</p>'''
        ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
              "url": site_url(route), "isPartOf": {"@type": "WebSite", "name": "4분 110박자", "url": site_url("")}}
        og_rel = "og/aed-none.png"
        self.og_queue.append(dict(route=og_rel, kicker="4분 밖 사각지대", title="4분(480걸음) 안에 AED가 없는 장소",
                                  stat=f'{len(over)}곳', stat_color="#C62828",
                                  sub=f'AI 추천 장소 {stats["places"]}곳 중 · 가장 먼 곳 {stats["max_km"]}km',
                                  foot=f'GenRank.com {self.week} 주 측정 · 국립중앙의료원 AED {self.aed_date}'))
        self.write_page(route, self.layout(route, title, desc, og_rel, ld, body), title, og_rel)

    # ================================================================ ABOUT
    def build_about(self):
        route = "about/"
        prefix = "../" * depth_of(route)
        P = self.P
        A = self.A
        st = P["stats"]
        am = P["aed_snapshot"]
        mm = P["measurement"]
        broad = P["broad_regions"]
        merged_all = []
        for p in P["places"]:
            for m in p.get("merged_slugs", []):
                merged_all.append(f'{m} → {p["slug"]}')
        models = ", ".join(A.get("per_model", {}).keys())
        unmeasured = A.get("unmeasured_active_questions", [])
        um = "".join(f'<li>{esc(u["slug"])} ({esc(u["theme"])})</li>' for u in unmeasured)
        broad_items = ", ".join(f'{b["name"]}({b["places_count"]}곳)' for b in broad)
        merged_items = ", ".join(merged_all) if merged_all else "없음"
        hv = self.AM.get("hours_variants", {})
        col = self.AM.get("totalCount", am["totalCount"])
        body = f'''{self.crumbs(prefix, [("첫 화면", ""), ("출처와 계산 방법", None)])}
<h1>출처와 계산 방법</h1>
<p>「4분 110박자」는 AI가 추천한 국내 장소 {st["places"]}곳마다 <b>심정지가 오면 4분(480걸음) 안에 뛰어갈 수 있는 자동심장충격기(AED)가 어느 쪽에 있고 몇 걸음인지</b>를 정적으로 보여 주는 사이트입니다. 모든 숫자는 아래 실측 자료에서만 나오며 지어낸 값은 없습니다.</p>

<h2 id="genrank">1. GenRank.com — AI가 무엇을 추천했고 AED를 말했는가</h2>
<dl class="stats">
<dt>측정 주</dt><dd>{esc(self.week)} (methodology {esc(str(P.get("methodology_version", "")))}) · <a class="link" href="{rel(prefix, "q/")}">질문 {len(P["questions"])}개</a></dd>
<dt>국내 장소 추천 질문</dt><dd>{st["questions_measured"]}개 측정 (활성 {st["questions_total_active"]}개 중 {st["questions_unmeasured"]}개는 이번 주 측정 없음)</dd>
<dt>AI 답변</dt><dd>{mm["responses_total"]}편 (AI {self.M}곳 × 질문 {st["questions_measured"]}개, 전부 정상 응답)</dd>
<dt>AED를 말한 답</dt><dd>{mm["responses_aed_direct"]}편 (자동심장충격기·심장충격기·제세동기·AED)</dd>
<dt>심폐소생술을 말한 답</dt><dd>{mm["responses_cpr"]}편</dd>
<dt>심정지·119·응급실 등을 말한 답</dt><dd>{mm["responses_cardiac_emergency"]}편</dd>
<dt>넓은 대조군</dt><dd>'안전' {A["broad_context_responses"]["responses_with_term"].get("안전", 0)}편 · '구조' {A["broad_context_responses"]["responses_with_term"].get("구조", 0)}편 · '응급'·'심장'·'119'·'병원' 0편</dd>
<dt>추천 장소 엔티티</dt><dd>{mm["unique_entities"]:,}개 (중복 제거)</dd>
<dt>AI 모델</dt><dd>{esc(models)}</dd>
</dl>
<p class="small">계수 규칙: 응답 원문에서 마크다운 링크 주소·URL을 지운 뒤 정규식으로 셉니다. 응답 1건에 여러 번 나와도 1편으로 셉니다. 응답 길이는 최소 {A["response_text_length"]["min"]}자·평균 {A["response_text_length"]["mean"]}자로, 0편이 짧은 답 때문이 아님을 대조군('안전' {A["broad_context_responses"]["responses_with_term"].get("안전", 0)}편)으로 확인했습니다. 출처: <a class="link" href="https://www.genrank.com/ko-kr/" target="_blank" rel="noopener">GenRank.com</a> API v2 (<code>/runs</code>, <code>/categories</code>, <code>/categories/{{key}}/questions</code>, <code>/questions/results</code>). GenRank 약관에 따라 출처를 표기하며 결과를 왜곡·재판매하지 않습니다.</p>
<ul class="rows">{um}</ul>

<h2 id="aed">2. 국립중앙의료원 전국 AED — data.go.kr 15000652</h2>
<dl class="stats">
<dt>받은 시각</dt><dd>{esc(P["aed_snapshot"]["fetched_at_kst"])}</dd>
<dt>totalCount</dt><dd>{col:,}건 → 페이지 {self.AM.get("pages", "?")}개(numOfRows {self.AM.get("numOfRows", 500)})로 전체 수집</dd>
<dt>좌표 유효</dt><dd>{am["valid"]:,}건 ({round(am["valid"] / col * 100, 2)}%) · 좌표 없음/범위 밖 {self.AM.get("skipped_no_coord", 0)}건 · 중복 일련번호 {self.AM.get("skipped_duplicate_serial", 0)}건</dd>
<dt>24시간 등록</dt><dd>{am["hours_24h_count"]:,}건 ({round(am["hours_24h_ratio"] * 100, 2)}%) — 0000~2400 {hv.get("24h_0000_2400", 0):,}건 + 0000~2359 {hv.get("24h_0000_2359", 0):,}건</dd>
<dt>그 밖의 운영시간</dt><dd>{hv.get("other", 0):,}건 (요일별 등록값을 원문 그대로 표기)</dd>
<dt>운영시간 정보 없음</dt><dd>{hv.get("none", 0):,}건</dd>
</dl>
<p class="small">운영시간 판정: 월~일·공휴일 시작 0000에 종료 2400이면 24시간, 종료가 2359인 변형 표기도 24시간으로 봤습니다(원문 표기 병기: "24시간으로 등록(월~일·공휴일 0000~2359)"). 공식 고지: 제공되는 위치정보 및 운영시간은 참고용이며 실제 운영 현황과 차이가 있을 수 있습니다.</p>

<h2 id="calc">3. 걸음 계산식</h2>
<ul class="rows">
<li><b>직선거리</b> d = 하버사인 거리(장소 좌표 ↔ AED 좌표)</li>
<li><b>보행거리</b> = d × {P["params"]["walk_detour"]} (도로 우회 보정 — 가정)</li>
<li><b>걸음</b> = 반올림(보행거리 ÷ {P["params"]["stride_m"]}m), <b>분</b> = 걸음 ÷ {P["params"]["steps_per_min"]}걸음/분</li>
<li><b>4분 컷</b>: 걸음 ≤ {P["params"]["four_min_steps"]} ⇔ 보행거리 ≤ {P["params"]["four_min_walk_m"]}m ⇔ 직선거리 ≤ {P["params"]["four_min_straight_m"]}m ({P["params"]["four_min_steps"]}걸음 × 0.75m = 360m)</li>
<li>110박자 = 110회/분(545.45ms 간격) — 가슴압박 권장 속도를 흉내 낸 참고 리듬이며 의학적 지시가 아닙니다.</li>
</ul>

<h2 id="select">4. 장소 선정 — 1,750개 엔티티에서 {st["places"]}곳으로</h2>
<p>점수 = 2 × 등장 질문 수 + 등장 응답 수. 점수순으로 후보를 훑으며 OSM Nominatim(<code>countrycodes=kr</code>, 초당 1회 이하, User-Agent 4min-110bpm-builder/1.0)로 대한민국 좌표를 확인해 상위 {st["places"]}곳을 확정했습니다. 후보 {st["candidates_considered"]}개 중 좌표를 찾지 못한 {st["geocode_no_result"]}개(해외 관광지·행사·복합 유산 포함)는 장소 페이지를 만들지 않고 <a class="link" href="{rel(prefix, "aed/none/")}">4분 밖·확인 못 한 목록</a>에 이름과 GenRank 링크로 남겼습니다.</p>
<p><b>광역 행정명 {len(broad)}개</b>는 장소 하나로 좌표를 찍지 않고 지역 페이지(/r/)로 분리했습니다. 이 중 {len(broad) - self.broad_built}개는 같은 시군구 지역 페이지(/r/)로 합쳐 보여 주고, 시도 단위 {self.broad_built}개는 광역 지역 페이지로 만듭니다: {esc(broad_items)}.</p>
<p><b>같은 곳을 가리키는 중복 엔티티 {len(merged_all)}개</b>는 대표 엔티티로 합쳐 점수·질문·답 편수를 합산했습니다: {esc(merged_items)}.</p>

<h2 id="limits">5. 한계</h2>
<ul class="rows">
<li>장소 좌표는 OSM Nominatim 검색 1순위의 대표점 1개입니다. 산·공원·섬처럼 넓은 곳은 입구·정상 등 한 지점 기준이라 실제 걷는 지점과 차이가 날 수 있습니다.</li>
<li>보행 우회 보정 ×{P["params"]["walk_detour"]}, 보폭 {P["params"]["stride_m"]}m, {P["params"]["steps_per_min"]}걸음/분은 가정이며 실제 도로·계단·경사에 따라 달라집니다.</li>
<li>운영시간은 공공데이터에 등록된 값이며 실제 운영과 다를 수 있습니다. 24시간 등록이어도 현장 사정으로 사용하지 못할 수 있습니다.</li>
<li>AED 좌표는 수시로 갱신됩니다. 이 빌드는 {esc(self.aed_date)} 자료 기준입니다.</li>
<li>GenRank 결과는 이번 주({esc(self.week)}) 측정 스냅샷이며 매주 달라집니다.</li>
<li>응급 시 119 우선. 이 서비스는 설치 위치 참고 정보이며 의학적 조언이 아닙니다.</li>
</ul>

<h2 id="licenses">6. 라이선스·고지</h2>
<p class="small">GenRank.com — 출처 표기, 왜곡·재판매 금지. 공공데이터포털 15000652 — 이용허락 제한 없음(무료). 지도 좌표 © OpenStreetMap contributors (Nominatim, ODbL 1.0). 방문자 브라우저에서 외부 API를 호출하지 않으며 모든 데이터는 빌드 시 정적 파일로 구워집니다. 키는 산출물에 없습니다.</p>
<p class="small">갱신: 매주 새 측정 주가 확정되면 GenRank 수집 → 감사 → AED 스냅샷 → 빌드 → 배포 순으로 다시 구웁니다. 상태 화면 미리보기는 <a class="link" href="{rel(prefix, "")}?state=error">첫 화면 ?state=</a> 로 확인할 수 있습니다.</p>'''
        title = "출처와 계산 방법 — 4분 110박자"
        desc = (f"GenRank {self.week} 주 측정 AI 답 {mm['responses_total']}편 중 AED {mm['responses_aed_direct']}편, 국립중앙의료원 AED {col:,}건, "
                f"하버사인×1.3·보폭 0.75m·480걸음 4분 컷 계산식과 한계.")
        ld = {"@context": "https://schema.org", "@type": "AboutPage", "name": title, "url": site_url(route),
              "description": desc}
        og_rel = "og/about.png"
        self.og_queue.append(dict(route=og_rel, kicker="출처와 계산 방법",
                                  title="GenRank 실측 · 국립중앙의료원 AED · OSM",
                                  stat=f'AED {col:,}건', stat_color="#151515",
                                  sub=f'AI 답 {mm["responses_total"]}편 중 AED {mm["responses_aed_direct"]}편 · 4분=480걸음=360m 보행',
                                  foot=f'GenRank.com {self.week} 주 측정 · data.go.kr 15000652'))
        self.write_page(route, self.layout(route, title, desc, og_rel, ld, body), title, og_rel)

    # ================================================================ 기타 파일
    def build_404(self):
        p = SITE + "/"
        body = (f'<section><h1>페이지를 찾지 못했습니다</h1>'
                f'<p>주소를 다시 확인하거나 <a class="link" href="{p}">첫 화면</a>에서 장소를 찾아보세요.</p>'
                f'<p><a class="primary" href="{p}">첫 화면으로</a></p></section>')
        html_text = self.layout("404.html", "페이지를 찾지 못했습니다 — 4분 110박자", "요청한 페이지가 없습니다.", "",
                                None, body, noindex=True, absolute=True)
        (DIST / "404.html").write_text(html_text, encoding="utf-8")

    def write_assets(self):
        sdir = DIST / "static"
        sdir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ASSETS / "style.css", sdir / "style.css")
        shutil.copyfile(ASSETS / "app.js", sdir / "app.js")
        favicon = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
                   '<rect width="32" height="32" rx="6" fill="#F7F5EF"/>'
                   '<path d="M16 28C10 23 3 18.4 3 11.7 3 7.4 6.3 4.5 10 4.5c2.6 0 4.8 1.4 6 3.6 1.2-2.2 3.4-3.6 6-3.6 3.7 0 7 2.9 7 7.2C29 18.4 22 23 16 28z" fill="#0E7A52"/>'
                   '<path d="M17.4 7 10.6 17.2h4.6L13.6 25l7.8-11.4h-4.8z" fill="#F7F5EF"/></svg>')
        (sdir / "favicon.svg").write_text(favicon, encoding="utf-8")
        idx = [[p["name"], p["slug"], p["nearest_steps"], 1 if p["in4"] else 0] for p in self.P["places"]]
        (sdir / "places-index.js").write_text("window.__PLACES__=" + json.dumps(idx, ensure_ascii=False) + ";\n", encoding="utf-8")
        # 공개 스냅샷(키 없음)
        ddir = DIST / "data"
        ddir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PLACES_FILE, ddir / "places.json")
        if AED_META_FILE.exists():
            shutil.copyfile(AED_META_FILE, ddir / "aed_meta.json")
        (ddir / "genrank_audit_headline.json").write_text(json.dumps({
            "week_start": self.week, "methodology_version": self.P.get("methodology_version"),
            "measurement": self.P["measurement"],
            "aed_snapshot": self.P["aed_snapshot"], "stats": self.P["stats"], "params": self.P["params"],
        }, ensure_ascii=False, indent=1), encoding="utf-8")

    def build_og(self):
        for job in self.og_queue:
            make_og(DIST / job["route"], job["kicker"], job["title"], job["stat"], job["stat_color"], job["sub"], job["foot"])

    def write_sitemap(self):
        lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        lastmod = self.generated or self.week
        for route, _t, _og in self.pages:
            lines.append(f'<url><loc>{esc(site_url(route))}</loc><lastmod>{esc(lastmod)}</lastmod></url>')
        lines.append('</urlset>')
        (DIST / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")

    # ================================================================ RUN
    def build(self):
        if DIST.exists():
            shutil.rmtree(DIST)
        DIST.mkdir(parents=True)
        self.write_assets()
        self.build_home()
        for p in self.P["places"]:
            self.build_place(p)
        for q in self.P["questions"]:
            self.build_question(q)
        self.build_q_index()
        for t in self.P["themes"]:
            self.build_theme(t)
        for r in self.P["regions"]:
            self.build_region(r)
        leaf_slugs = {r["slug"] for r in self.P["regions"]}
        leaf_first = {r["leaf"].split()[0] for r in self.P["regions"]}
        self.broad_built = 0
        for b in self.P["broad_regions"]:
            if b["slug"] in leaf_slugs:
                continue
            lp = b["match"].get("leaf_prefix")
            if lp and lp in leaf_first:
                continue  # 같은 시군구 지역 페이지가 이미 있다(예: 서울 용산구, 경북 영양군)
            self.build_broad(b)
            self.broad_built += 1
        self.build_none()
        self.build_about()
        self.build_404()
        self.build_og()
        self.write_sitemap()
        print(json.dumps({"pages": len(self.pages), "og_images": len(self.og_queue),
                          "places": len(self.P["places"]), "questions": len(self.P["questions"]),
                          "themes": len(self.P["themes"]), "regions_leaf": len(self.P["regions"]),
                          "regions_broad": len(self.P["broad_regions"])}, ensure_ascii=False))


if __name__ == "__main__":
    Site().build()

#!/usr/bin/env python3
"""4분 110박자 — 75초 시연 영상용 실브라우저(라이브 사이트) 조작·녹화 스크립트.

라이브 https://k198km-hue.github.io/4min-110bpm/ 를 Playwright Chromium(1920×1080)으로
실제 클릭·입력·휠 스크롤하며 녹화한다. 화면 표시 배율만 CSS zoom 1.9 로 키워
(1010px 폭 반응형 레이아웃 그대로) 1920×1080 화면에 꽉 차게 보여 준다.

출력: demo/_src/raw/session.webm + demo/_src/raw/times.json (t0 기준 상대 시각 기록)
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]          # work/4min-110bpm
SRC = ROOT / "demo" / "_src"
RAW = SRC / "raw"
BASE = "https://k198km-hue.github.io/4min-110bpm/"
W, H = 1920, 1080
ZOOM = "1.9"

t0 = 0.0
log: dict = {"events": [], "rects": {}}


def now() -> float:
    return time.monotonic() - t0


def mark(name: str, **kw):
    e = {"name": name, "t": round(now(), 3)}
    e.update(kw)
    log["events"].append(e)
    print(f"[{e['t']:6.2f}] {name} {kw if kw else ''}", flush=True)


def at(t: float):
    """절대 시각(초)까지 대기."""
    d = t0 + t - time.monotonic()
    if d > 0:
        time.sleep(d)
    else:
        print(f"  (late {-d:.2f}s at {t})", flush=True)


def rect(pg, js: str):
    r = pg.evaluate(js)
    return r


def glide(pg, x1: float, y1: float, dur: float, steps: int = 24):
    """현재 마우스 위치에서 (x1,y1)까지 dur 초 동안 부드럽게 이동."""
    if dur <= 0:
        pg.mouse.move(x1, y1)
        return
    pos = log.get("_mouse", (1750.0, 1000.0))
    x0, y0 = pos
    for i in range(1, steps + 1):
        s = i / steps
        e = s * s * (3 - 2 * s)
        pg.mouse.move(x0 + (x1 - x0) * e, y0 + (y1 - y0) * e)
        log["_mouse"] = (x0 + (x1 - x0) * e, y0 + (y1 - y0) * e)
        time.sleep(dur / steps)


def wheel_smooth(pg, dy: float, dur: float, steps: int = 14):
    for i in range(steps):
        pg.mouse.wheel(0, dy / steps)
        time.sleep(dur / steps)


def main() -> int:
    global t0
    if RAW.exists():
        shutil.rmtree(RAW)
    RAW.mkdir(parents=True)

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(
            viewport={"width": W, "height": H},
            device_scale_factor=1,
            record_video_dir=str(RAW),
            record_video_size={"width": W, "height": H},
        )
        ctx.add_init_script("""
(function(){
  function z(){ try{ if(document.documentElement){ document.documentElement.style.zoom='1.9'; return true; } }catch(e){} return false; }
  if(!z()){ var o=new MutationObserver(function(){ if(z()) o.disconnect(); }); o.observe(document,{childList:true,subtree:true}); }
  document.addEventListener('DOMContentLoaded', z);
})();
""")
        pg = ctx.new_page()
        log["_mouse"] = (1750.0, 1000.0)

        pg.goto(BASE, wait_until="load")
        time.sleep(0.05)
        t0 = time.monotonic()
        mark("home_loaded")

        # ---- 타이밍(초, t0 기준) -------------------------------------------
        # b1 0.30–5.96 | b2 6.20–11.45 | b3 11.88–18.73 | b4 19.40–22.82
        # b5 23.10–40.48 | b6 42.45–48.00 | b7 48.75–62.70 | b8 63.05–75.30
        # ---------------------------------------------------------------------
        # b1 hook: 418 숫자 쪽으로 천천히 커서
        at(0.7)
        glide(pg, 470, 350, 2.4)
        at(3.3)
        glide(pg, 520, 385, 0.5)

        # b2: finding 상자 → 110박자 시작 버튼으로
        at(8.3)
        glide(pg, 800, 505, 0.9)
        at(10.4)
        start = rect(pg, "(()=>{const r=document.getElementById('start').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
        log["rects"]["start"] = start
        glide(pg, start["x"], start["y"], 0.7)
        at(11.50)
        pg.mouse.down(); time.sleep(0.06); pg.mouse.up()
        mark("click_start", x=round(start["x"]), y=round(start["y"]))

        # b3: 110박자 동작 — 커서는 아래쪽으로 비켜 두었다가 탭 상자로
        at(12.2)
        glide(pg, 1750, 1000, 0.8)
        at(13.4)
        tap = rect(pg, "(()=>{const r=document.getElementById('tap').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
        log["rects"]["tap"] = tap
        glide(pg, tap["x"], tap["y"], 0.6)
        for i, tt in enumerate([14.70, 15.30, 15.90, 16.50, 17.10, 17.70], 1):
            at(tt)
            pg.mouse.down(); time.sleep(0.05); pg.mouse.up()
            mark(f"tap{i}", steps=480 - i)

        # b4: 4분 경과 화면 (?state=done)
        at(18.78)
        pg.goto(BASE + "?state=done", wait_until="load")
        mark("nav_done")
        log["_mouse"] = (1750.0, 1000.0)
        pg.mouse.move(1750, 1000)
        time.sleep(0.4)
        r119 = rect(pg, "(()=>{const els=[...document.querySelectorAll('#done .call119, .notice .act a.call')];const r=els[els.length-1].getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,top:r.top+window.scrollY}})()")
        log["rects"]["call119_done"] = r119
        done_top = rect(pg, "(()=>{const d=document.getElementById('done');const r=d.getBoundingClientRect();return {top:r.top+window.scrollY}})()")["top"]
        log["rects"]["done_top"] = done_top
        at(20.30)
        wheel_smooth(pg, max(0, done_top - 240), 0.9)
        at(21.45)
        mark("at_done_panel", scrollY=round(pg.evaluate("window.scrollY")))
        vis = rect(pg, "(()=>{const els=[...document.querySelectorAll('#done .call119, .notice .act a.call')];const el=els[els.length-1];const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
        glide(pg, vis["x"], vis["y"], 0.7)
        mark("hover_119")

        # b5: 홈 첫 화면의 finding 상자 → #gap (145/155 · 63,718건) → footer 출처
        at(22.95)
        pg.goto(BASE, wait_until="load")
        mark("nav_home2")
        log["_mouse"] = (1750.0, 1000.0)
        pg.mouse.move(1750, 1000)
        time.sleep(0.15)
        finding = rect(pg, "(()=>{const r=document.querySelector('.finding').getBoundingClientRect();return {x:r.x+r.width*0.55,y:r.y+r.height*0.45}})()")
        log["rects"]["finding"] = finding
        at(26.9)
        glide(pg, finding["x"], finding["y"], 0.9)
        gap = rect(pg, "(()=>{const r=document.getElementById('gap').getBoundingClientRect();return {top:r.top+window.scrollY}})()")
        log["rects"]["gap_top"] = gap["top"]
        at(32.1)
        wheel_smooth(pg, gap["top"] - 120, 0.9)
        at(33.3)
        mark("at_gap", scrollY=round(pg.evaluate("window.scrollY")), doc=pg.evaluate("document.documentElement.scrollHeight"))

        # ---- b6: 검색 → 국립중앙박물관 장소 페이지 -------------------------
        at(40.62)
        pg.mouse.wheel(0, -9000)
        time.sleep(0.15)
        search_top = rect(pg, "(()=>{const r=document.getElementById('search').getBoundingClientRect();return {top:r.top+window.scrollY}})()")
        pg.mouse.wheel(0, search_top["top"] - 30)
        time.sleep(0.3)
        mark("at_search", scrollY=round(pg.evaluate("window.scrollY")))
        inp = rect(pg, "(()=>{const r=document.getElementById('search-input').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
        log["rects"]["search_input"] = inp
        glide(pg, inp["x"], inp["y"], 0.25)
        pg.mouse.click(inp["x"], inp["y"])
        time.sleep(0.1)
        pg.keyboard.type("국립", delay=160)
        mark("typed_국립")
        time.sleep(0.35)
        res = rect(pg, "(()=>{const a=document.querySelector('#search-results a');if(!a)return null;const r=a.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,txt:a.textContent}})()")
        log["rects"]["first_result"] = res
        mark("results", **({"first": res["txt"]} if res else {}))
        if res:
            glide(pg, res["x"], res["y"], 0.3)
            with pg.expect_navigation(wait_until="load"):
                pg.mouse.click(res["x"], res["y"])
            mark("nav_place")
        log["_mouse"] = (1750.0, 1000.0)
        pg.mouse.move(1750, 1000)
        time.sleep(0.3)
        # 스크롤 0 상태에서 모든 목표 위치를 한 번에 잰다(문서 좌표)
        pos = rect(pg, """(()=>{const h2=[...document.querySelectorAll('h2')];
          const aed=h2.find(x=>x.textContent.includes('가까운 AED 3곳'));
          const ctx=h2.find(x=>x.textContent.includes('이렇게 추천'));
          const lk=document.querySelector('a[href*="genrank.com/ko-kr/e/"]');
          const y=e=>e?Math.round(e.getBoundingClientRect().top+window.scrollY):null;
          return {aed:y(aed), ctx:y(ctx), lk:y(lk), sh:document.documentElement.scrollHeight}})()""")
        log["rects"]["place"] = pos
        mark("place_pos", **pos)
        aed_target = max(0, pos["aed"] - 90)
        ctx_target = max(0, pos["ctx"] - 70)
        at(43.2)
        wheel_smooth(pg, aed_target, 0.8)
        at(44.3)
        mark("at_aed3", scrollY=round(pg.evaluate("window.scrollY")))
        at(45.5)
        wheel_smooth(pg, ctx_target - aed_target, 0.8)
        at(46.6)
        mark("at_ctx", scrollY=round(pg.evaluate("window.scrollY")))
        if pos["lk"] is not None:
            vy = pos["lk"] - ctx_target
            if 100 < vy < 960:
                glide(pg, 1176, vy + 20, 0.6)
                mark("hover_genrank", vy=round(vy))

        # ---- b7: 사각지대 /aed/none/ → 오류 ?state=error --------------------
        at(48.02)
        pg.goto(BASE + "aed/none/", wait_until="load")
        mark("nav_none")
        log["_mouse"] = (1750.0, 1000.0)
        pg.mouse.move(1750, 1000)
        time.sleep(0.2)
        dokdo = rect(pg, "(()=>{const els=[...document.querySelectorAll('a,h3,strong,b')];const el=els.find(x=>x.textContent.trim()==='독도');if(!el)return null;const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
        log["rects"]["dokdo"] = dokdo
        at(52.6)
        if dokdo:
            glide(pg, dokdo["x"], dokdo["y"], 0.8)
        at(57.42)
        pg.goto(BASE + "?state=error", wait_until="load")
        mark("nav_error")
        log["_mouse"] = (1750.0, 1000.0)
        pg.mouse.move(1750, 1000)
        time.sleep(0.2)
        retry = rect(pg, "(()=>{const b=document.querySelector('.notice .act button');const r=b.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
        log["rects"]["retry"] = retry
        at(59.0)
        glide(pg, retry["x"], retry["y"], 0.8)
        at(60.2)
        glide(pg, 1700, 900, 0.9)

        at(63.3)
        mark("end")
        ctx.close()
        b.close()

    log.pop("_mouse", None)
    (RAW / "times.json").write_text(json.dumps(log, ensure_ascii=False, indent=1))
    print("saved", RAW / "times.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""D2 — 상위 300곳 선정 · Nominatim 좌표(캐시) · 최근접 AED·걸음 계산 → data/places.json

단계:
  python3 pipeline/places.py --geocode --max-seconds 240   # 후보를 순위대로 좌표 조회(캐시·재개)
  python3 pipeline/places.py --finalize                     # 300곳 확정 + 최근접 AED 매칭 + places.json
  python3 pipeline/places.py --report                       # 결과 요약 출력

원칙:
  - 지어낸 수 0: 모든 좌표는 OSM Nominatim(countrycodes=kr), 모든 AED 거리는 aed_snapshot.json 실데이터.
  - Nominatim 초당 1회 이하, User-Agent '4min-110bpm-builder/1.0'. 캐시: data/places_geocode.json.
  - 좌표를 못 찾은 곳(해외·비장소 포함)·광역 행정명·중복 엔티티는 정직하게 따로 기록한다.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
AUDIT = DATA / "genrank_real_audit.json"
GEO_CACHE = DATA / "places_geocode.json"
PLACES_JSON = DATA / "places.json"
PLACES_META = DATA / "places_meta.json"
AED_SNAP = DATA / "aed" / "aed_snapshot.json"
AED_META = DATA / "aed" / "aed_meta.json"
KST = timezone(timedelta(hours=9))
UA = "4min-110bpm-builder/1.0"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
TARGET_PLACES = 300

# 계산 가정 (docs/DATA_PIPELINE.md §5)
WALK_DETOUR = 1.3
STRIDE_M = 0.75
STEPS_PER_MIN = 120
FOUR_MIN_STEPS = 480
FOUR_MIN_WALK_M = FOUR_MIN_STEPS * STRIDE_M      # 360m
FOUR_MIN_STRAIGHT_M = FOUR_MIN_WALK_M / WALK_DETOUR  # 276.9m

# 광역 행정명 엔티티(장소가 아니라 지역 이름만 있는 것) → /r/ 지역 페이지로 분리.
# match: {"province": 시도약칭} 또는 {"leaf_prefix": 시군구 이름}
BROAD_ADMIN: dict[str, dict] = {
    "제주": {"label": "제주", "match": {"province": "제주"}},
    "서울": {"label": "서울", "match": {"province": "서울"}},
    "부산": {"label": "부산", "match": {"province": "부산"}},
    "대구": {"label": "대구", "match": {"province": "대구"}},
    "대전": {"label": "대전", "match": {"province": "대전"}},
    "강원도": {"label": "강원", "match": {"province": "강원"}},
    "전남": {"label": "전남", "match": {"province": "전남"}},
    "경주": {"label": "경주", "match": {"leaf_prefix": "경주시"}},
    "부여": {"label": "부여", "match": {"leaf_prefix": "부여군"}},
    "거제": {"label": "거제", "match": {"leaf_prefix": "거제시"}},
    "통영": {"label": "통영", "match": {"leaf_prefix": "통영시"}},
    "강릉": {"label": "강릉", "match": {"leaf_prefix": "강릉시"}},
    "속초": {"label": "속초", "match": {"leaf_prefix": "속초시"}},
    "여수": {"label": "여수", "match": {"leaf_prefix": "여수시"}},
    "평창": {"label": "평창", "match": {"leaf_prefix": "평창군"}},
    "전주": {"label": "전주", "match": {"leaf_prefix": "전주시"}},
    "원주": {"label": "원주", "match": {"leaf_prefix": "원주시"}},
    "포천": {"label": "포천", "match": {"leaf_prefix": "포천시"}},
    "가평": {"label": "가평", "match": {"leaf_prefix": "가평군"}},
    "단양": {"label": "단양", "match": {"leaf_prefix": "단양군"}},
    "고창": {"label": "고창", "match": {"leaf_prefix": "고창군"}},
    "신안군": {"label": "신안군", "match": {"leaf_prefix": "신안군"}},
    "수원시": {"label": "수원", "match": {"leaf_prefix": "수원시"}},
    "홍천군": {"label": "홍천군", "match": {"leaf_prefix": "홍천군"}},
    "경북-영양군": {"label": "영양군", "match": {"leaf_prefix": "영양군"}},
    "강원도-삼척": {"label": "삼척", "match": {"leaf_prefix": "삼척시"}},
    "충청도-제천": {"label": "제천", "match": {"leaf_prefix": "제천시"}},
    "서울-용산": {"label": "서울 용산구", "match": {"leaf_prefix": "용산구"}},
    "강원-춘천": {"label": "춘천", "match": {"leaf_prefix": "춘천시"}},
    "강원도-양양": {"label": "양양", "match": {"leaf_prefix": "양양군"}},
    "고령": {"label": "고령", "match": {"leaf_prefix": "고령군"}},
    "김해": {"label": "김해", "match": {"leaf_prefix": "김해시"}},
    "안동": {"label": "안동", "match": {"leaf_prefix": "안동시"}},
    "보령": {"label": "보령", "match": {"leaf_prefix": "보령시"}},
    "송파": {"label": "서울 송파구", "match": {"leaf_prefix": "송파구"}},
    "전남-여수": {"label": "여수", "match": {"leaf_prefix": "여수시"}},
    "충북-단양": {"label": "단양", "match": {"leaf_prefix": "단양군"}},
    "익산": {"label": "익산", "match": {"leaf_prefix": "익산시"}},
    "인제": {"label": "인제", "match": {"leaf_prefix": "인제군"}},
}

# 같은 곳을 가리키는 중복 엔티티 → 대표 엔티티로 합침(수동 큐레이션, 코드에 공개)
MERGE_MAP: dict[str, str] = {
    "설악산-국립공원": "설악산",
    "한라산-국립공원": "한라산",
    "광안리-해수욕장": "광안리",
    "해운대": "부산-해운대해수욕장",
    "국립현대미술관": "국립현대미술관-서울",
    "북촌": "북촌-한옥마을",
    "익선동": "익선동-한옥거리",
    "대천해수욕장": "보령-대천-해수욕장",
    "변산해수욕장": "부안-변산반도해수욕장",
    "변산반도": "변산반도국립공원",
    "가평-남이섬": "남이섬",
    "덕유산국립공원": "덕유산",
    "오대산국립공원": "오대산",
    "경포대-해변": "경포해변",
    "다대포": "다대포해수욕장",
    "남산-공원": "남산",
    "북악스카이웨이-팔각정": "북악스카이웨이",
    "제주-우도": "우도",
    "해인사-장경판전": "해인사",
    "창덕궁-후원": "창덕궁",
    "서피비치": "양양-서피비치",
    "외도": "거제-외도-보타니아",
    "신두리-해안사구": "태안-신두리해수욕장",
    "강릉-경포대해수욕장": "경포해변",
    "덕수궁관": "국립현대미술관-덕수궁관",
    "서울관": "국립현대미술관-서울",
    "북한산-백운대": "북한산",
    "서울-창덕궁": "창덕궁",
    "완도-청산도": "청산도",
    "창덕궁과-후원": "창덕궁",
    "영일대": "영일대-해수욕장",
    "어린이대공원": "서울어린이대공원",
    "충남-보령-원산도": "원산도",
}

PROVINCE_SHORT = {
    "서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천",
    "광주광역시": "광주", "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종",
    "경기도": "경기", "강원특별자치도": "강원", "강원도": "강원", "충청북도": "충북", "충청남도": "충남",
    "전북특별자치도": "전북", "전라북도": "전북", "전라남도": "전남", "경상북도": "경북",
    "경상남도": "경남", "제주특별자치도": "제주",
    "전남광주통합특별시": "전남광주", "전남광주통합": "전남광주",
}
METRO = {"서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종"}

# Nominatim 질의에서 앞에 붙은 지역 이름을 떼기 위한 토큰
PREFIX_TOKENS = set("""
서울 부산 대구 인천 광주 대전 울산 세종 경기 강원 충북 충남 전북 전남 경북 경남 제주
서울특별시 부산광역시 대구광역시 인천광역시 광주광역시 대전광역시 울산광역시 세종특별자치시
경기도 강원도 강원특별자치도 충청북도 충청남도 전라북도 전라남도 경상북도 경상남도 제주특별자치도 제주도
충청도 경상도 전라도 한국
가평 태안 고성 여수 완도 신안 인제 평창 양양 삼척 부안 보령 포항 영월 동해 단양 통영 거제 속초 강릉
원주 홍천 영덕 해남 목포 순천 안성 포천 제천 충주 청주 전주 군산 익산 나주 김천 안동 구미 창원 진주
사천 김해 밀양 양산 수원 용인 성남 파주 김포 양평 화성 오산 이천 여주 연천 철원 화천 양구 태백
여의도
정선 횡성 춘천 보은 옥천 영동 금산 논산 계룡 공주 아산 천안 예산 서산 당진 홍성 보령 부여 서천
청양 함평 영광 장성 담양 곡성 구례 화순 나주 무안 영암 강진 해남 완도 진도 신안 목포 여수 순천
광양 고흥 보성 장흥
""".split())

ADMIN_GENERIC = {"강원도", "경상도", "충청도", "전라도", "경기도", "제주도", "강원특별자치도", "전라남도", "경상북도", "충청남도", "전라북도", "경상남도", "충청북도"}


def now_kst() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


# ---------------------------------------------------------------- 입력
def load_inputs():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    week = audit["week_start"]
    weekly = json.loads((DATA / "genrank" / week / "questions_results.json").read_text(encoding="utf-8"))
    qindex = json.loads((DATA / "genrank" / "questions_index.json").read_text(encoding="utf-8"))
    return audit, weekly, qindex


def entity_stats(audit: dict, weekly: dict) -> dict:
    """엔티티별 (질문 집합, 응답 집합) — 주별 원문에서 직접 센다."""
    stats: dict[str, dict] = {}
    for e in audit["entities"]:
        stats[e["slug"]] = {"questions": set(), "responses": set()}
    for q in weekly["questions"]:
        for ri, r in enumerate(q["responses"]):
            if r.get("status") != "ok":
                continue
            rid = f"{q['slug']}#{r.get('model_id', ri)}"
            for e in r.get("entities", []):
                s = stats.setdefault(e["slug"], {"questions": set(), "responses": set()})
                s["questions"].add(q["slug"])
                s["responses"].add(rid)
    return stats


def build_candidates(audit: dict, weekly: dict) -> list[dict]:
    """광역·중복 정제 후 점수순 후보 목록. score = 2×등장 질문 수 + 등장 응답 수."""
    stats = entity_stats(audit, weekly)
    by_slug = {e["slug"]: e for e in audit["entities"]}
    merges_into: dict[str, list[str]] = {}
    for alias, canon in MERGE_MAP.items():
        if alias in by_slug and canon in by_slug:
            merges_into.setdefault(canon, []).append(alias)
    out = []
    for e in audit["entities"]:
        slug = e["slug"]
        if slug in MERGE_MAP and MERGE_MAP[slug] in by_slug:
            continue  # 별칭은 대표 엔티티로 합쳐졌다
        if slug in BROAD_ADMIN:
            continue  # 광역 행정명 → /r/ 지역 페이지
        qs = set(stats.get(slug, {}).get("questions", set()))
        rs = set(stats.get(slug, {}).get("responses", set()))
        names = [e["name"]]
        merged = merges_into.get(slug, [])
        for a in merged:
            qs |= stats.get(a, {}).get("questions", set())
            rs |= stats.get(a, {}).get("responses", set())
            names.append(by_slug[a]["name"])
        themes = list(e.get("themes", []))
        for a in merged:
            for t in by_slug[a].get("themes", []):
                if t not in themes:
                    themes.append(t)
        out.append({
            "slug": slug, "name": e["name"], "names": names, "merged_slugs": sorted(merged),
            "entity_id": e["id"], "question_count": len(qs), "response_count": len(rs),
            "questions": sorted(qs), "themes": themes,
            "score": 2 * len(qs) + len(rs),
        })
    out.sort(key=lambda c: (-c["score"], -c["question_count"], -c["response_count"], c["name"]))
    return out


# ---------------------------------------------------------------- Nominatim
# 일반명사만 남는 질의(예: "해수욕장", "국립공원")는 다른 동네를 잘못 물어오므로 질의하지 않는다.
GENERIC_TOKENS = {
    "해수욕장", "해변", "국립공원", "공원", "산", "봉", "섬", "전망대", "박물관", "미술관", "시장",
    "마을", "코스", "거리", "온천", "동굴", "계곡", "호수", "저수지", "수목원", "정원", "사찰", "성",
    "궁", "릉", "유적", "유적지", "한옥마을", "해안", "해안사구", "사구", "둘레길", "올레길",
    "출렁다리", "케이블카", "아쿠아리움", "비치", "자연휴양림", "휴양림", "해양공원", "근린공원",
}


def query_variants(name: str) -> list[str]:
    n0 = re.sub(r"\s+", " ", name.strip())
    vs: list[str] = []

    def add(s: str):
        s = re.sub(r"\s+", " ", s.strip()).strip(",·-")
        if len(s) < 2 or s in vs:
            return
        # 공백을 지운 변형도 함께(예: "북촌 한옥마을" → "북촌한옥마을", "전주한옥마을")
        if s not in vs:
            vs.append(s)
        ns = s.replace(" ", "")
        if ns != s and len(ns) >= 2 and ns not in vs:
            vs.append(ns)

    def core_ok(s: str) -> bool:
        toks = s.split()
        if not toks:
            return False
        if len(toks) == 1 and toks[0] in GENERIC_TOKENS:
            return False
        return True

    parens = re.findall(r"\(([^)]*)\)", n0)
    n1 = re.sub(r"\([^)]*\)", "", n0).strip()
    n1 = re.sub(r"\s+", " ", n1)
    if n1 in ADMIN_GENERIC:
        # "강원도 (삼척)" → 괄호 안 지명을 먼저
        for p in parens:
            add(re.sub(r"[^가-힣A-Za-z0-9 ]", " ", p))
        for p in parens:
            add(p)
    else:
        if core_ok(n0):
            add(n0)
        if n1 != n0 and len(n1) >= 2 and core_ok(n1):
            add(n1)
        for p in parens:
            if len(p) >= 2 and p not in ("섬", "쇼핑몰"):
                pp = re.sub(r"[^가-힣A-Za-z0-9 ]", " ", p).strip()
                if core_ok(pp):
                    add(pp)
    if "," in n1:
        add(n1.split(",")[0])
    for base in list(vs):
        toks = base.split()
        t = list(toks)
        while len(t) > 1 and t[0] in PREFIX_TOKENS:
            t = t[1:]
            cand = " ".join(t)
            if core_ok(cand):
                add(cand)
        if "·" in base:
            add(base.replace("·", " "))
    # 순서: 원문 → 공백 뺌 → 앞 지역명 뗀 것 → 괄호 안
    return vs[:6]


def load_geo_cache() -> dict:
    if GEO_CACHE.exists():
        return json.loads(GEO_CACHE.read_text(encoding="utf-8"))
    return {"queries": {}, "entities": {}}


def save_geo_cache(cache: dict):
    cache["updated_at_kst"] = now_kst()
    tmp = GEO_CACHE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    tmp.replace(GEO_CACHE)


_last_request = [0.0]


def nominatim_query(q: str, cache: dict) -> dict:
    if q in cache["queries"]:
        return cache["queries"][q]
    params = {"q": q + ", 대한민국", "format": "jsonv2", "addressdetails": 1, "limit": 1,
              "countrycodes": "kr", "accept-language": "ko"}
    url = NOMINATIM + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        wait = 1.05 - (time.time() - _last_request[0])
        if wait > 0:
            time.sleep(wait)
        _last_request[0] = time.time()
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=30)
        except Exception as ex:  # 네트워크 오류 → 잠시 후 재시도
            time.sleep(3 * (attempt + 1))
            continue
        if r.status_code == 200:
            try:
                data = r.json()
            except Exception:
                data = []
            if data:
                x = data[0]
                try:
                    lat, lon = float(x["lat"]), float(x["lon"])
                except Exception:
                    lat = lon = None
                if lat is not None and 33.0 <= lat <= 39.2 and 124.0 <= lon <= 132.5:
                    rec = {"status": "ok", "lat": lat, "lon": lon, "display_name": x.get("display_name", ""),
                           "category": x.get("category"), "type": x.get("type"),
                           "place_rank": x.get("place_rank"), "importance": x.get("importance"),
                           "osm_type": x.get("osm_type"), "osm_id": x.get("osm_id"),
                           "address": x.get("address", {}), "name": x.get("name")}
                else:
                    rec = {"status": "no_result", "reason": "outside_korea_bounds"}
            else:
                rec = {"status": "no_result", "reason": "nominatim_empty"}
            rec["query"] = q
            rec["queried_at_kst"] = now_kst()
            cache["queries"][q] = rec
            return rec
        if r.status_code in (429, 503):
            time.sleep(15 * (attempt + 1))
            continue
        cache["queries"][q] = {"status": "error", "http": r.status_code, "query": q, "queried_at_kst": now_kst()}
        return cache["queries"][q]
    return {"status": "error", "reason": "retries_exhausted", "query": q}


def geocode_entity(cand: dict, cache: dict) -> dict:
    """캐시에 없으면 질의 변형을 차례로 시도. 결과를 cache['entities'][slug] 에 저장."""
    ent = cache["entities"].get(cand["slug"])
    if ent and ent.get("status") in ("ok", "no_result"):
        return ent
    tried = []
    result = None
    for q in query_variants(cand["name"]):
        rec = nominatim_query(q, cache)
        tried.append(q)
        if rec.get("status") == "ok":
            result = rec
            break
        if rec.get("status") == "error":
            # 일시 오류 — 다음 실행에서 재시도할 수 있게 pending 으로 둔다
            ent = {"status": "pending", "tried": tried, "last_error": rec.get("http") or rec.get("reason")}
            cache["entities"][cand["slug"]] = ent
            save_geo_cache(cache)
            return ent
    ent = {"status": "ok" if result else "no_result", "tried": tried, "queried_at_kst": now_kst()}
    if result:
        ent["result"] = result
    cache["entities"][cand["slug"]] = ent
    save_geo_cache(cache)
    return ent


def geocode_pool(max_seconds: float = 240.0):
    audit, weekly, qindex = load_inputs()
    cands = build_candidates(audit, weekly)
    cache = load_geo_cache()
    t0 = time.time()
    found = 0
    pending = 0
    considered = 0
    for c in cands:
        if found >= TARGET_PLACES:
            break
        ent = cache["entities"].get(c["slug"])
        if ent and ent.get("status") == "ok":
            found += 1
            considered += 1
            continue
        if ent and ent.get("status") == "no_result":
            considered += 1
            continue
        if time.time() - t0 > max_seconds:
            pending += 1
            break
        res = geocode_entity(c, cache)
        considered += 1
        if res.get("status") == "ok":
            found += 1
    save_geo_cache(cache)
    # 진행 현황
    ok = sum(1 for s, v in cache["entities"].items() if v.get("status") == "ok")
    no = sum(1 for s, v in cache["entities"].items() if v.get("status") == "no_result")
    print(json.dumps({"found_ok": ok, "no_result": no, "target": TARGET_PLACES,
                      "queries_cached": len(cache["queries"]), "considered_this_run": considered,
                      "elapsed_s": round(time.time() - t0, 1),
                      "remaining_to_target": max(0, TARGET_PLACES - found)}, ensure_ascii=False))
    return 0 if found >= TARGET_PLACES else 3


# ---------------------------------------------------------------- D2 정밀 매칭(2차, limit=8 + 점수)
REFINE_CACHE = DATA / "places_geocode2.json"

HINTS = {
    "지리산": ["지리산국립공원", "지리산 국립공원"],
    "덕유산": ["덕유산국립공원", "덕유산 국립공원"],
    "소백산": ["소백산국립공원", "소백산 국립공원"],
    "오대산": ["오대산국립공원", "오대산 국립공원"],
    "태백산": ["태백산국립공원", "태백산 국립공원"],
    "주왕산": ["주왕산국립공원", "주왕산 국립공원"],
    "계룡산": ["계룡산국립공원", "계룡산 국립공원"],
    "무등산": ["무등산국립공원", "무등산 국립공원"],
    "우도": ["우도 우도면"],
    "전주-한옥마을": ["전주한옥마을", "전주 한옥마을"],
    "속초-해수욕장": ["속초해수욕장"],
    "안동-하회마을": ["하회마을"],
    "담양-죽녹원": ["죽녹원"],
    "간절곶": ["간절곶 울주군", "간절곶"],
    "서촌": ["서촌 서울", "서촌 종로구"],
    "남포동": ["남포동 부산", "남포동 중구 부산"],
    "용평": ["용평면", "용평리조트"],
    "월출산": ["월출산국립공원"],
    "첨성대": ["첨성대 경주", "첨성대 경주시"],
    "남해-섬": ["남해도", "남해군"],
    "성수동": ["성수동1가", "성수동2가", "성수동 성동구"],
    "n서울타워": ["N서울타워 전망대", "서울타워", "남산서울타워"],
}

# 국내 좌표 조회에서 제외할 이름: 해외 목적지가 국내 같은 이름 업소·마을로 잘못 붙는 것을 막는다(수동 목록, 코드에 공개).
FOREIGN_OR_SKIP_SLUGS = {
    "발리", "자유의-여신상", "피크닉-서울-전시공간", "벌툰", "아이르",
    "몰디브", "산토리니", "인도네시아", "스타필드", "조선왕릉", "남해안",
    "서촌", "남포동", "용평", "남해-섬",
}
MULTI_SKIP_RE = re.compile(r"여러 지점|연계 코스|→")

CAT_SCORE = {
    ("natural", "peak"): 4, ("natural", "volcano"): 4, ("natural", "beach"): 4, ("natural", "cave_entrance"): 4,
    ("natural", "saddle"): 4, ("natural", "cape"): 4, ("natural", "bay"): 3, ("natural", "wood"): 3,
    ("natural", "water"): 2, ("natural", "grass"): 2, ("natural", "islet"): 3, ("natural", "*"): 2,
    ("place", "island"): 4, ("place", "islet"): 4, ("place", "archipelago"): 4, ("place", "quarter"): 3,
    ("place", "neighbourhood"): 3, ("place", "locality"): 2, ("place", "suburb"): 2,
    ("place", "village"): -3, ("place", "hamlet"): -3, ("place", "*"): 1,
    ("tourism", "attraction"): 4, ("tourism", "museum"): 4, ("tourism", "gallery"): 4, ("tourism", "theme_park"): 4,
    ("tourism", "zoo"): 4, ("tourism", "aquarium"): 4, ("tourism", "viewpoint"): 3, ("tourism", "artwork"): 3,
    ("tourism", "information"): 1, ("tourism", "hotel"): -4, ("tourism", "guest_house"): -4, ("tourism", "motel"): -4,
    ("tourism", "*"): 1,
    ("historic", "*"): 4,
    ("leisure", "park"): 4, ("leisure", "garden"): 4, ("leisure", "nature_reserve"): 4, ("leisure", "sauna"): -4,
    ("leisure", "*"): 1,
    ("boundary", "national_park"): 3, ("boundary", "administrative"): -3, ("boundary", "*"): 0,
    ("waterway", "*"): 2, ("man_made", "*"): 2, ("aerialway", "*"): 2,
    ("amenity", "place_of_worship"): 4, ("amenity", "library"): 4, ("amenity", "parking"): 0, ("amenity", "toilets"): 0,
    ("amenity", "bicycle_rental"): 0, ("amenity", "police"): -2, ("amenity", "*"): -4,
    ("building", "*"): 1,
    ("highway", "bus_stop"): 0, ("highway", "pedestrian"): 1, ("highway", "*"): 0,
    ("railway", "*"): 0, ("information", "guidepost"): 1,
    ("shop", "*"): -4, ("office", "quango"): 1, ("office", "*"): -4, ("craft", "*"): -4, ("healthcare", "*"): -4,
    ("landuse", "*"): -2, ("military", "*"): -4,
}

TOKEN_ALIASES = {
    "충남": ["충청남도"], "충북": ["충청북도"], "전남": ["전라남도", "전남광주통합"], "전북": ["전라북도", "전북특별자치도"],
    "경남": ["경상남도"], "경북": ["경상북도"], "경기": ["경기도"], "강원": ["강원특별자치도", "강원도"],
    "강원도": ["강원특별자치도"], "충청도": ["충청북도", "충청남도"], "경상도": ["경상북도", "경상남도"],
    "전라도": ["전라북도", "전라남도", "전남광주통합"], "제주도": ["제주특별자치도"], "전남광주": ["전남광주통합"],
}


def _norm(s: str) -> str:
    return re.sub(r"[\s()\[\]·.,'\"-]", "", s or "").lower()


def _tokens(name: str) -> list[str]:
    parens = re.findall(r"\(([^)]*)\)", name)
    n1 = re.sub(r"\([^)]*\)", "", name).strip()
    if n1 in ADMIN_GENERIC and parens:
        n1 = parens[0]
    toks = [t for t in re.split(r"\s+", n1) if t and t not in ("·",)]
    return toks or [name.strip()]


def type_score(r: dict) -> int:
    cat, typ = r.get("category"), r.get("type")
    if (cat, typ) in CAT_SCORE:
        return CAT_SCORE[(cat, typ)]
    if (cat, "*") in CAT_SCORE:
        return CAT_SCORE[(cat, "*")]
    return 0


def score_result(cand: dict, r: dict) -> dict:
    disp_n = _norm(r.get("display_name", ""))
    toks = _tokens(cand["name"])
    hit = 0
    for t in toks:
        tn = _norm(t)
        if tn in disp_n:
            hit += 1
            continue
        if any(_norm(a) in disp_n for a in TOKEN_ALIASES.get(t, [])):
            hit += 1
    cov = hit / len(toks) if toks else 0.0
    ts = type_score(r)
    exact = 1 if _norm(r.get("name") or "") == _norm(cand["name"]) else 0
    imp = float(r.get("importance") or 0.0)
    ok = (cov >= 0.999) and (ts >= 0)
    return {"ok": ok, "cov": round(cov, 3), "ts": ts, "exact": exact, "importance": imp,
            "sort": (1 if ok else 0, ts, exact, imp, cov)}


def load_refine_cache() -> dict:
    if REFINE_CACHE.exists():
        return json.loads(REFINE_CACHE.read_text(encoding="utf-8"))
    return {"queries": {}, "entities": {}}


def save_refine_cache(cache: dict):
    cache["updated_at_kst"] = now_kst()
    tmp = REFINE_CACHE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    tmp.replace(REFINE_CACHE)


def nominatim_multi(q: str, cache2: dict):
    if q in cache2["queries"]:
        return cache2["queries"][q]
    params = {"q": q + ", 대한민국", "format": "jsonv2", "addressdetails": 1, "limit": 8,
              "countrycodes": "kr", "accept-language": "ko"}
    url = NOMINATIM + "?" + urllib.parse.urlencode(params)
    out = []
    for attempt in range(3):
        wait = 1.05 - (time.time() - _last_request[0])
        if wait > 0:
            time.sleep(wait)
        _last_request[0] = time.time()
        try:
            resp = requests.get(url, headers={"User-Agent": UA}, timeout=30)
        except Exception:
            time.sleep(3 * (attempt + 1))
            continue
        if resp.status_code == 200:
            try:
                data = resp.json()
            except Exception:
                data = []
            for x in data or []:
                try:
                    lat, lon = float(x["lat"]), float(x["lon"])
                except Exception:
                    continue
                if not (33.0 <= lat <= 39.2 and 124.0 <= lon <= 132.5):
                    continue
                out.append({"status": "ok", "lat": lat, "lon": lon, "display_name": x.get("display_name", ""),
                            "category": x.get("category"), "type": x.get("type"),
                            "place_rank": x.get("place_rank"), "importance": x.get("importance"),
                            "osm_type": x.get("osm_type"), "osm_id": x.get("osm_id"),
                            "address": x.get("address", {}), "name": x.get("name"), "query": q})
            cache2["queries"][q] = out
            return out
        if resp.status_code in (429, 503):
            time.sleep(15 * (attempt + 1))
            continue
        break
    return None


def refine_entity(cand: dict, c1: dict, c2: dict) -> dict:
    slug = cand["slug"]
    hints = list(HINTS.get(slug, []))
    base = [v for v in query_variants(cand["name"]) if v not in hints]
    variants = hints + base
    best = None
    best_sc = None
    tried: list[str] = []

    def consider(r):
        nonlocal best, best_sc
        sc = score_result(cand, r)
        if sc["ok"] and (best_sc is None or sc["sort"] > best_sc["sort"]):
            best, best_sc = r, sc

    # 1) 1차 캐시 결과가 힌트 없는 엔티티면 그대로 평가(추가 요청 0)
    c1ent = c1.get("entities", {}).get(slug)
    if not hints and c1ent and c1ent.get("status") == "ok" and c1ent.get("result"):
        r = dict(c1ent["result"])
        r["source"] = "nominatim_v1"
        consider(r)
        tried.append("cache1")

    # 2) 질의 변형/힌트 — 이미 0건으로 확인된 질의는 건너뛴다
    n_new = 0
    for v in variants:
        if best_sc and best_sc["ts"] >= 0:
            break
        if v in tried:
            continue
        already = c1.get("queries", {}).get(v)
        if v not in hints and already is not None and already.get("status") == "no_result":
            continue
        if v in c2["queries"]:
            results = c2["queries"][v]
        else:
            if n_new >= 4:
                break
            results = nominatim_multi(v, c2)
            n_new += 1
            save_refine_cache(c2)
            if results is None:
                return {"status": "pending", "tried": tried}
        tried.append(v)
        for r in results or []:
            consider(r)

    ent = {"status": "ok" if best else "no_result", "tried": tried, "queried_at_kst": now_kst()}
    if best:
        best["source"] = best.get("source") or "nominatim_v2"
        ent["result"] = best
        ent["score"] = {k: best_sc[k] for k in ("cov", "ts", "exact", "importance")}
    c2["entities"][slug] = ent
    save_refine_cache(c2)
    return ent


def refine_pool(max_seconds: float = 240.0):
    audit, weekly, qindex = load_inputs()
    cands = build_candidates(audit, weekly)
    c1 = load_geo_cache()
    c2 = load_refine_cache()
    t0 = time.time()
    accepted = 0
    for c in cands:
        if accepted >= TARGET_PLACES:
            break
        slug = c["slug"]
        ent = c2["entities"].get(slug)
        if ent and ent.get("status") in ("ok", "no_result"):
            if ent["status"] == "ok":
                accepted += 1
            continue
        if slug in FOREIGN_OR_SKIP_SLUGS or MULTI_SKIP_RE.search(c["name"]):
            c2["entities"][slug] = {"status": "no_result", "reason": "curated_skip", "tried": [], "queried_at_kst": now_kst()}
            save_refine_cache(c2)
            continue
        if time.time() - t0 > max_seconds:
            break
        res = refine_entity(c, c1, c2)
        if res.get("status") == "ok":
            accepted += 1
    save_refine_cache(c2)
    ok = sum(1 for v in c2["entities"].values() if v.get("status") == "ok")
    no = sum(1 for v in c2["entities"].values() if v.get("status") == "no_result")
    print(json.dumps({"accepted_in_order_up_to": accepted, "entities_ok": ok, "entities_no_result": no,
                      "queries_cached": len(c2["queries"]), "elapsed_s": round(time.time() - t0, 1),
                      "target": TARGET_PLACES}, ensure_ascii=False))
    return 0 if ok >= TARGET_PLACES else 3


# ---------------------------------------------------------------- 지역·매칭
# 알려진 섬 등 Nominatim 주소에 시도가 빠진 곳의 사실 보정(추정 없음: 행정구역 상식).
REGION_OVERRIDES = {
    "강화도": {"province": "인천", "leaf": "강화군"},
    "거제도": {"province": "경남", "leaf": "거제시"},
    "덕적도": {"province": "인천", "leaf": "옹진군"},
    "석모도": {"province": "인천", "leaf": "강화군"},
}


def region_from_address(addr: dict, display_name: str = "") -> dict:
    """Nominatim address → {province, leaf, slug, label}. 주소에 시군구가 없으면 display_name 조각에서 찾는다."""
    parts = [p.strip() for p in (display_name or "").split(",")]
    prov_raw = addr.get("province") or addr.get("state") or ""
    if not prov_raw:
        c = addr.get("city") or ""
        if c in PROVINCE_SHORT or c in ("전남광주통합특별시",):
            prov_raw = c
    if not prov_raw:
        for p in parts:
            if p in PROVINCE_SHORT:
                prov_raw = p
                break
    if prov_raw:
        province = PROVINCE_SHORT.get(prov_raw) or re.sub(r"(특별자치도|특별시|광역시|도)$", "", prov_raw)
    else:
        province = ""
    metro = province in METRO
    leaf = ""
    if metro:
        leaf = addr.get("borough") or addr.get("city_district") or addr.get("county") or addr.get("district") or ""
        if leaf and not (leaf.endswith("구") or leaf.endswith("군")):
            leaf = ""
    if not leaf and not metro:
        city = addr.get("city") or addr.get("county") or ""
        if city == prov_raw or city == province:
            city = ""
        sub = addr.get("city_district") or ""
        if sub and not sub.endswith("구"):
            sub = ""
        leaf = (city + (" " + sub if sub else "")).strip()
    # display_name 조각으로 보완: 구/시/군 이름 찾기
    if not leaf:
        gus = [p for p in parts if p.endswith("구") and 1 < len(p) <= 6 and p not in ("지구", "연구", "전구")]
        sis = [p for p in parts if (p.endswith("시") or p.endswith("군")) and 1 < len(p) <= 4 and " " not in p and p not in PROVINCE_SHORT]
        if metro:
            if gus:
                leaf = gus[0]
            elif sis:
                leaf = sis[0]
        else:
            base = sis[-1] if sis else ""
            gu = gus[0] if gus else ""
            leaf = (base + (" " + gu if gu else "")).strip()
    if province and not leaf:
        leaf = "전역"
    if not province:
        province = "지역미상"
        leaf = leaf or "미상"
    slug = f"{province}-{leaf}".replace(" ", "-")
    return {"province": province, "leaf": leaf, "slug": slug, "label": ("지역 미상" if province == "지역미상" else f"{province} {leaf}".strip())}


def match_broad_regions(place_regions: list[dict]) -> None:
    for slug, spec in BROAD_ADMIN.items():
        pass


def place_matches_broad(reg: dict, spec: dict) -> bool:
    m = spec["match"]
    if "province" in m and reg["province"] == m["province"]:
        return True
    if "leaf_prefix" in m and reg["leaf"].startswith(m["leaf_prefix"]):
        return True
    return False


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def finalize():
    audit, weekly, qindex = load_inputs()
    cands = build_candidates(audit, weekly)
    cache = load_geo_cache()
    snap = json.loads(AED_SNAP.read_text(encoding="utf-8"))
    aed_meta = json.loads(AED_META.read_text(encoding="utf-8")) if AED_META.exists() else {}
    aeds = snap["aed"]
    aed_lat = [float(a["lat"]) for a in aeds]
    aed_lon = [float(a["lon"]) for a in aeds]
    aed_24 = [bool(a.get("hours_24h")) for a in aeds]

    week = audit["week_start"]
    qtext = {q["slug"]: q["text"] for q in qindex["questions"]}
    qtheme = {q["slug"]: q["theme"] for q in qindex["questions"]}
    qmeasured = {q["slug"]: q["measured"] for q in qindex["questions"]}
    qresp = {q["slug"]: q.get("responses_ok", 0) for q in qindex["questions"]}
    qaudit = {q["slug"]: q for q in audit["questions"]}

    # 후보를 순위대로 훑어 좌표가 있는 상위 300곳 확정 (정밀 매칭 캐시가 있으면 그것을 쓴다)
    c2 = load_refine_cache()
    use_c2 = bool(c2.get("entities"))
    selected = []
    skipped_no_result = []
    for c in cands:
        ent = c2["entities"].get(c["slug"]) if use_c2 else cache["entities"].get(c["slug"])
        if ent and ent.get("status") == "ok" and ent.get("result"):
            selected.append((c, ent["result"]))
            if len(selected) >= TARGET_PLACES:
                break
        elif ent and ent.get("status") == "no_result":
            skipped_no_result.append({"slug": c["slug"], "name": c["name"], "rank": len(selected) + len(skipped_no_result) + 1,
                                      "score": c["score"], "question_count": c["question_count"],
                                      "response_count": c["response_count"], "reason": ent.get("reason", ""),
                                      "tried": ent.get("tried", [])})
    if len(selected) < TARGET_PLACES:
        print(f"WARN: 좌표 확보 장소 {len(selected)}곳 < 목표 {TARGET_PLACES}. --refine 을 더 실행하세요.", file=sys.stderr)

    places = []
    for i, (c, geo) in enumerate(selected, 1):
        reg = region_from_address(geo.get("address", {}), geo.get("display_name", ""))
        if c["slug"] in REGION_OVERRIDES:
            ov = REGION_OVERRIDES[c["slug"]]
            reg = {"province": ov["province"], "leaf": ov["leaf"], "slug": f'{ov["province"]}-{ov["leaf"]}'.replace(" ", "-"),
                   "label": f'{ov["province"]} {ov["leaf"]}'}
        lat, lon = geo["lat"], geo["lon"]
        cand_idx = []
        # 후보 AED: 위경도 창을 0.06도(약 6.6km)부터 넓혀가며 최소 3곳(또는 전체)을 찾는다.
        # 4분(277m)·8분(554m) 안 개수는 6.6km 창 안에서 정확히 셀 수 있다.
        for win in (0.06, 0.2, 0.5, 1.0, 2.0):
            cand_idx = []
            for j in range(len(aeds)):
                if abs(aed_lat[j] - lat) <= win and abs(aed_lon[j] - lon) <= win * 1.25:
                    cand_idx.append((haversine_m(lat, lon, aed_lat[j], aed_lon[j]), j))
            if len(cand_idx) >= 3:
                break
        cand_idx.sort(key=lambda x: x[0])
        nearest = []
        within4 = within8 = 0
        nearest24 = None
        # 4분(직선 276.9m) 안 개수 — 후보 반경 0.06도(≈6.6km) 안이면 충분
        for d, j in cand_idx:
            walk_m = d * WALK_DETOUR
            steps = int(round(walk_m / STRIDE_M))
            if steps <= FOUR_MIN_STEPS:
                within4 += 1
            if steps <= FOUR_MIN_STEPS * 2:
                within8 += 1
            if nearest24 is None and aed_24[j]:
                nearest24 = {"steps": steps, "dist_m": round(d, 1), "km": round(d / 1000, 2),
                             "in4": steps <= FOUR_MIN_STEPS,
                             "org": aeds[j].get("org", ""), "place": aeds[j].get("place", ""),
                             "serial": aeds[j].get("serial", "")}
            if len(nearest) < 3:
                a = aeds[j]
                nearest.append({
                    "serial": a.get("serial", ""), "org": a.get("org", ""), "place": a.get("place", ""),
                    "address": a.get("address", ""), "sido": a.get("sido", ""), "gugun": a.get("gugun", ""),
                    "lat": a.get("lat", ""), "lon": a.get("lon", ""),
                    "dist_m": round(d, 1), "walk_m": round(walk_m, 1), "steps": steps,
                    "minutes": round(steps / STEPS_PER_MIN, 2), "in4": steps <= FOUR_MIN_STEPS,
                    "hours_24h": bool(a.get("hours_24h")), "hours_variant": a.get("hours_variant"),
                    "hours_text": a.get("hours_text", ""),
                    "tel": a.get("clerkTel", ""), "managerTel": a.get("managerTel", ""),
                    "model": a.get("model", ""), "mfg": a.get("mfg", ""),
                })
            # 정렬돼 있으므로 8분(960걸음)을 넘고, 가까운 3곳·24시간 AED를 이미 찾았으면 더 볼 필요 없다
            if steps > 2 * FOUR_MIN_STEPS and len(nearest) >= 3 and nearest24 is not None:
                break
        near = nearest[0] if nearest else None
        place = {
            "id": i, "slug": c["slug"], "name": c["name"], "merged_slugs": c.get("merged_slugs", []),
            "entity_id": c["entity_id"], "entity_url": f"https://www.genrank.com/ko-kr/e/{urllib.parse.quote(c['slug'])}",
            "score": c["score"], "question_count": c["question_count"], "response_count": c["response_count"],
            "questions": c["questions"], "themes": c["themes"],
            "lat": lat, "lon": lon, "display_name": geo.get("display_name", ""),
            "osm": {"category": geo.get("category"), "type": geo.get("type"), "place_rank": geo.get("place_rank"),
                    "importance": geo.get("importance"), "osm_type": geo.get("osm_type"), "osm_id": geo.get("osm_id")},
            "region": reg,
            "nearest": nearest,
            "nearest_steps": near["steps"] if near else None,
            "nearest_dist_m": near["dist_m"] if near else None,
            "nearest_km": round(near["dist_m"] / 1000.0, 2) if near else None,
            "in4": bool(near and near["steps"] <= FOUR_MIN_STEPS),
            "aed_within_4min": within4, "aed_within_8min": within8,
            "nearest_24h": nearest24,
            "hours_unknown": bool(near and near["hours_variant"] in (None, "none")),
        }
        places.append(place)

    # 지역 묶음
    regions: dict[str, dict] = {}
    for p in places:
        r = p["region"]
        rg = regions.setdefault(r["slug"], {"slug": r["slug"], "province": r["province"], "leaf": r["leaf"],
                                             "label": r["label"], "places": []})
        rg["places"].append(p["slug"])
    region_list = []
    for slug, rg in regions.items():
        ps = [p for p in places if p["region"]["slug"] == slug]
        region_list.append({**rg, "places_count": len(ps), "in4_count": sum(1 for p in ps if p["in4"]),
                            "none_count": sum(1 for p in ps if not p["in4"]),
                            "best": min(ps, key=lambda p: p["nearest_steps"] if p["nearest_steps"] is not None else 10**9)["slug"]})
    region_list.sort(key=lambda r: (-r["places_count"], r["label"]))

    # 광역 행정명 → 지역 페이지
    broad = []
    for slug, spec in BROAD_ADMIN.items():
        e = next((x for x in audit["entities"] if x["slug"] == slug), None)
        if not e:
            continue
        st = entity_stats(audit, weekly).get(slug, {"questions": set(), "responses": set()})
        matching = [p["slug"] for p in places if place_matches_broad(p["region"], spec)]
        broad.append({"slug": slug, "name": e["name"], "label": spec["label"], "match": spec["match"],
                      "question_count": len(st["questions"]), "response_count": len(st["responses"]),
                      "questions": sorted(st["questions"]), "themes": e.get("themes", []),
                      "entity_url": f"https://www.genrank.com/ko-kr/e/{urllib.parse.quote(slug)}",
                      "places": matching, "places_count": len(matching),
                      "in4_count": sum(1 for p in places if p["slug"] in matching and p["in4"])})

    # 테마 → 질문/장소
    themes_order = ["산·등산", "해변", "국립공원", "미술관·박물관", "문화명소", "관광명소", "유네스코", "섬"]
    theme_key = {"산·등산": "mountains", "해변": "beaches", "국립공원": "parks", "미술관·박물관": "museums",
                 "문화명소": "culture", "관광명소": "attractions", "유네스코": "unesco", "섬": "islands"}
    theme_category = {"산·등산": "places-travel-mountains", "해변": "places-travel-beaches",
                      "국립공원": "places-travel-parks", "미술관·박물관": "places-cultural",
                      "문화명소": "places-cultural", "관광명소": "places-travel-attractions",
                      "유네스코": "places-travel-unesco", "섬": "places-travel-islands"}
    themes = []
    for t in themes_order:
        qs = [q for q in qindex["questions"] if q["theme"] == t]
        ps = [p["slug"] for p in places if t in p["themes"]]
        themes.append({"key": theme_key[t], "name": t, "category_key": theme_category[t],
                       "questions": [{"slug": q["slug"], "text": q["text"], "measured": q["measured"],
                                      "responses_ok": q.get("responses_ok", 0)} for q in qs],
                       "places": ps, "places_count": len(ps),
                       "in4_count": sum(1 for p in places if p["slug"] in ps and p["in4"])})

    # 질문 (측정 28문)
    questions = []
    for q in audit["questions"]:
        if not q.get("measured"):
            continue
        slug = q["slug"]
        ps = [p for p in places if slug in p["questions"]]
        ps_sorted = sorted(ps, key=lambda p: (p["nearest_steps"] if p["nearest_steps"] is not None else 10**9, -p["score"]))
        idx = next(x for x in qindex["questions"] if x["slug"] == slug)
        questions.append({"slug": slug, "text": q["text"], "theme": q["theme"], "week_start": week,
                          "responses_ok": q["responses_ok"], "aed_direct": q["aed_direct"], "cpr": q["cpr"],
                          "cardiac_emergency": q["cardiac_emergency"],
                          "categories": idx.get("categories", []),
                          "entities_total": q.get("entity_count", 0),
                          "places": [p["slug"] for p in ps_sorted],
                          "places_count": len(ps_sorted),
                          "in4_count": sum(1 for p in ps_sorted if p["in4"])})

    # 전체 통계
    n = len(places)
    in4 = sum(1 for p in places if p["in4"])
    stats = {
        "places": n, "in4": in4, "over4": n - in4,
        "in4_ratio": round(in4 / n, 4) if n else None,
        "within4_zero": sum(1 for p in places if p["aed_within_4min"] == 0),
        "hours_unknown_nearest": sum(1 for p in places if p["hours_unknown"]),
        "nearest_not_24h_in4": sum(1 for p in places if p["in4"] and not (p["nearest"] and p["nearest"][0]["hours_24h"])),
        "median_steps": sorted(p["nearest_steps"] for p in places)[n // 2] if n else None,
        "max_steps": max((p["nearest_steps"] for p in places), default=None),
        "max_km": max((p["nearest_km"] for p in places), default=None),
        "geocode_no_result": len(skipped_no_result),
        "questions_total_active": len(qindex["questions"]),
        "questions_measured": len(questions),
        "questions_unmeasured": len(qindex["questions"]) - len(questions),
        "themes": len(themes), "leaf_regions": len(region_list), "broad_regions": len(broad),
        "candidates_total": len(cands),
        "candidates_considered": len(selected) + len(skipped_no_result),
    }

    out = {
        "generated_at_kst": now_kst(),
        "week_start": week,
        "methodology_version": audit.get("methodology_version"),
        "measurement": {"questions_measured": audit["totals"]["questions_measured"],
                        "responses_total": audit["totals"]["responses_total"],
                        "responses_aed_direct": audit["totals"]["responses_aed_direct"],
                        "responses_cpr": audit["totals"]["responses_cpr"],
                        "responses_cardiac_emergency": audit["totals"]["responses_cardiac_emergency"],
                        "unique_entities": audit["totals"]["unique_entities"]},
        "aed_snapshot": {"fetched_at_kst": snap.get("fetched_at_kst"), "totalCount": snap.get("totalCount"),
                         "valid": len(aeds),
                         "hours_24h_count": sum(1 for a in aeds if a.get("hours_24h")),
                         "hours_24h_ratio": round(sum(1 for a in aeds if a.get("hours_24h")) / len(aeds), 4) if aeds else None,
                         "source": snap.get("source")},
        "params": {"walk_detour": WALK_DETOUR, "stride_m": STRIDE_M, "steps_per_min": STEPS_PER_MIN,
                   "four_min_steps": FOUR_MIN_STEPS, "four_min_walk_m": FOUR_MIN_WALK_M,
                   "four_min_straight_m": round(FOUR_MIN_STRAIGHT_M, 1)},
        "stats": stats,
        "places": places,
        "regions": region_list,
        "broad_regions": broad,
        "themes": themes,
        "questions": questions,
        "no_result_entities": skipped_no_result,
    }
    PLACES_JSON.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    meta = {k: v for k, v in out.items() if k not in ("places", "regions", "broad_regions", "themes", "questions", "no_result_entities")}
    meta["no_result_entities_count"] = len(skipped_no_result)
    meta["no_result_entities_sample"] = [x["name"] for x in skipped_no_result[:40]]
    PLACES_META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    return 0


def report():
    d = json.loads(PLACES_JSON.read_text(encoding="utf-8"))
    print(json.dumps(d["stats"], ensure_ascii=False, indent=1))
    print("no_result:", [x["name"] for x in d["no_result_entities"][:20]], "...")
    print("regions:", [(r["label"], r["places_count"], r["in4_count"]) for r in d["regions"][:12]])
    print("broad:", [(b["name"], b["places_count"]) for b in d["broad_regions"]])
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--geocode", action="store_true")
    ap.add_argument("--refine", action="store_true", help="2차 정밀 매칭(limit=8 + 점수·커버리지) 캐시·재개")
    ap.add_argument("--finalize", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--max-seconds", type=float, default=240.0)
    a = ap.parse_args()
    if a.geocode:
        return geocode_pool(a.max_seconds)
    if a.refine:
        return refine_pool(a.max_seconds)
    if a.finalize:
        return finalize()
    if a.report:
        return report()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())

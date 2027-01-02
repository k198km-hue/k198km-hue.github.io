#!/usr/bin/env python3
"""GenRank API v2에서 '4분 110박자'가 쓰는 국내 장소 질문 32개의 이번 주 결과를 수집·캐시한다.

호출하는 GenRank.com API v2 엔드포인트 (모두 GET, Authorization: Bearer $GENRANK_API_KEY):
  https://www.genrank.com/api/v2/runs?language=ko&weeks=3
  https://www.genrank.com/api/v2/categories?language=ko&limit=1000
  https://www.genrank.com/api/v2/categories/{key}/questions?language=ko&limit=200
  https://www.genrank.com/api/v2/questions/results?language=ko&slugs=<질문 slug 32개>
실제 응답 발췌: data/genrank_api_sample.json · 전체 응답 캐시: data/genrank_raw/*.json → data/genrank/2026-12-27/questions_results.json

실행: python3 pipeline/fetch_genrank.py        # 이미 받은 응답은 캐시에서 읽어 한도를 쓰지 않는다
한도: /questions/results 는 반환 질문 수만큼 일·월 한도 차감(32문=32건). 일요일(KST)은 기본 한도(분 10·일 100)로 내려가므로 주간 수집은 월~토에.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.audit import THEMES, SLUG_THEME, DOMESTIC_SLUGS  # noqa: E402
from pipeline.gr_client import GenRankClient  # noqa: E402

CATEGORY_KEYS = [
    "places-travel", "places-cultural", "places-travel-mountains", "places-travel-beaches",
    "places-travel-parks", "places-travel-attractions", "places-travel-unesco", "places-travel-islands",
]


def main():
    c = GenRankClient()
    runs = c.get("/runs", {"weeks": 3})  # GET https://www.genrank.com/api/v2/runs?language=ko&weeks=3
    completed = [r for r in runs.get("runs", []) if r.get("status") == "completed"]
    week = max(r["week_start"] for r in completed) if completed else None
    print("week_start(completed):", week)
    cats = c.get("/categories", {"limit": 1000})  # GET https://www.genrank.com/api/v2/categories?language=ko&limit=1000
    print("categories total:", cats.get("total"))
    qmeta = {}
    for key in CATEGORY_KEYS:
        d = c.get(f"/categories/{key}/questions", {"limit": 200})  # GET https://www.genrank.com/api/v2/categories/{key}/questions?language=ko&limit=200
        for q in d.get("questions") or []:
            if q.get("status") == "active":
                qmeta.setdefault(q["slug"], {"slug": q["slug"], "text": q.get("text"), "categories": []})
                qmeta[q["slug"]]["categories"].append(key)
    missing_meta = [s for s in DOMESTIC_SLUGS if s not in qmeta]
    print("questions with active metadata:", len(qmeta), "| target slugs without metadata:", missing_meta)

    results = {}
    slugs = list(DOMESTIC_SLUGS)
    for i in range(0, len(slugs), 50):
        d = c.get("/questions/results", {"slugs": ",".join(slugs[i:i + 50])})  # GET https://www.genrank.com/api/v2/questions/results?language=ko&slugs=...
        for r in d.get("results", []):
            results[r["question"]["slug"]] = r
        for s in d.get("missing", []) or []:
            print("  missing:", s)

    wk = week or sorted({r.get("week_start") for r in results.values() if r.get("week_start")})[-1]
    out = {"week_start": wk, "source": "GenRank.com API v2 /questions/results language=ko",
           "questions": [{"slug": s, "theme": SLUG_THEME[s], "text": (results.get(s, {}).get("question") or {}).get("text"),
                          **{k: v for k, v in results.get(s, {}).items() if k != "question"}} for s in slugs if s in results],
           "unmeasured": [s for s in slugs if s not in results]}
    p = ROOT / "data" / "genrank" / wk
    p.mkdir(parents=True, exist_ok=True)
    (p / "questions_results.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    idx = [{"slug": s, "theme": SLUG_THEME[s], "text": qmeta.get(s, {}).get("text"),
            "categories": qmeta.get(s, {}).get("categories", []),
            "measured": any(x.get("status") == "ok" for x in (results.get(s, {}).get("responses") or [])),
            "week_start": results.get(s, {}).get("week_start"),
            "responses_ok": sum(1 for x in (results.get(s, {}).get("responses") or []) if x.get("status") == "ok"),
            "entity_count": len(results.get(s, {}).get("entities") or [])} for s in slugs]
    (ROOT / "data" / "genrank" / "questions_index.json").write_text(
        json.dumps({"week_start": wk, "questions": idx}, ensure_ascii=False, indent=1), encoding="utf-8")
    n_measured = sum(1 for q in idx if q["measured"])
    print("saved data/genrank/%s/questions_results.json (%d questions, %d measured)" % (wk, len(slugs), n_measured))
    print("quota state:", json.dumps({k: v for k, v in c.state.items() if k != "last_call"}, ensure_ascii=False))


if __name__ == "__main__":
    main()

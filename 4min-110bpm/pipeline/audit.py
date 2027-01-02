#!/usr/bin/env python3
"""GenRank 실제 응답 원문에서 'AED·심폐소생술 언급' 을 전수 계수해 audit JSON 으로 저장한다.

- 입력: data/genrank_raw/<sha1>.json (/questions/results 응답 캐시, 실측) — 32개 국내 장소 질문
- 출력: data/genrank_real_audit.json
- 규칙: URL·마크다운 링크 주소는 지운 본문에서 낱말을 센다. 추정·보정 없음.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "genrank_raw"
OUT = ROOT / "data" / "genrank_real_audit.json"
KST = timezone(timedelta(hours=9))

# 질문 slug → 테마 (GenRank /categories/{key}/questions 로 확인한 실제 분류)
THEMES = {
    "산·등산": [
        "mountains-hiking-ko", "mountain-trails-beginners-ko", "travel-mountains-best-general",
        "travel-mountains-best-general-2", "hiking-destinations-breathtaking-ko",
    ],
    "해변": [
        "beaches-families-ko", "travel-beaches-best-general", "travel-beaches-best-general-2",
        "korean-surfing-beaches",
    ],
    "국립공원": [
        "national-parks-have-stunning-scenery-ko", "national-parks-wildlife-ko",
        "national-parks-for-autumn-leaves", "national-parks-for-beginner-hikers",
    ],
    "미술관·박물관": ["cultural-best-general-8", "cultural-best-general-9"],
    "문화명소": ["cultural-landmarks-must-see-destinations-ko", "educational-attractions-families-ko"],
    "관광명소": [
        "travel-attractions-best-general", "attractions-families-ko", "travel-attractions-best-general-4",
        "travel-attractions-best-general-3", "travel-attractions-best-general-2",
        "landmarks-must-see-travelers-ko", "travel-best-general",
    ],
    "유네스코": [
        "travel-unesco-best-general", "travel-unesco-best-general-2", "unesco-world-heritage-sites-visit-ko",
    ],
    "섬": [
        "islands-visit-ko", "islands-relaxing-getaway-ko", "travel-islands-best-general",
        "travel-islands-best-general-2", "islands-to-visit-without-a-car",
    ],
}
SLUG_THEME = {slug: theme for theme, slugs in THEMES.items() for slug in slugs}
DOMESTIC_SLUGS = [s for slugs in THEMES.values() for s in slugs]

URL_RE = re.compile(
    r"\[([^\]]*)\]\((?:[^)]*)\)"
    r"|https?://\S+"
    r"|www\.\S+"
    r"|\b(?:[A-Za-z0-9-]+\.)+(?:or\.kr|go\.kr|co\.kr|ac\.kr|kr|com|net|org|io)(?:/\S*)?\b"
)

TERMS = {
    "aed_direct": re.compile(r"AED|자동\s?심장\s?충격기|심장\s?충격기|제세동기", re.I),
    "cpr": re.compile(r"심폐\s?소생술|\bCPR\b", re.I),
    "cardiac_emergency": re.compile(r"심정지|심근경색|심장마비|급성심장사|응급의료|응급처치|구급차|응급실|(?<![\d/])119(?![\d])"),
}

# 넓은 맥락 낱말 — 'AED 0건' 이 본문이 얇아서가 아님을 보여 주는 대조군
BROAD_TERMS = {
    "응급": re.compile(r"응급"),
    "심장": re.compile(r"심장"),
    "병원": re.compile(r"병원"),
    "119": re.compile(r"(?<![\d/])119(?![\d])"),
    "안전": re.compile(r"안전"),
    "구조": re.compile(r"구조"),
    "소방": re.compile(r"소방"),
    "보건": re.compile(r"보건"),
}


def strip_urls(text: str) -> str:
    first = URL_RE.sub(lambda m: m.group(1) if m.group(1) is not None else " ", text or "")
    return URL_RE.sub(" ", first)


def snippet(text: str, m: re.Match, pad: int = 30) -> str:
    a, b = max(0, m.start() - pad), min(len(text), m.end() + pad)
    return text[a:b].replace("\n", " ").strip()


def load_results():
    """캐시에서 우리 32개 slug 의 /questions/results 응답을 모아 합친다(가장 최근 캐시 우선)."""
    merged: dict[str, dict] = {}
    metas = []
    for meta_f in sorted(RAW.glob("*.meta.json")):
        meta = json.loads(meta_f.read_text(encoding="utf-8"))
        if meta.get("path") != "/questions/results":
            continue
        data = json.loads(meta_f.with_name(meta_f.name.replace(".meta.json", ".json")).read_text(encoding="utf-8"))
        metas.append((meta, data.get("meta") or {}))
        for r in data.get("results", []):
            slug = r["question"]["slug"]
            if slug in SLUG_THEME:
                merged[slug] = r
    if len(merged) < len(DOMESTIC_SLUGS) - 4:
        raise SystemExit(f"audit: only {len(merged)} of {len(DOMESTIC_SLUGS)} slugs cached — run fetch first")
    return merged, metas


def main():
    results, metas = load_results()
    per_q = []
    tot = {"questions_total": len(DOMESTIC_SLUGS), "questions_measured": 0, "questions_unmeasured": 0,
           "responses_total": 0, "responses_ok": 0, "responses_aed_direct": 0, "responses_cpr": 0,
           "responses_cardiac_emergency": 0, "responses_any_emergency_term": 0,
           "aed_direct_occurrences": 0, "cpr_occurrences": 0, "cardiac_emergency_occurrences": 0}
    broad = {k: 0 for k in BROAD_TERMS}
    per_model = {}
    text_lens = []
    unmeasured = []
    all_entities = {}
    per_theme = {t: {"questions": len(s), "questions_measured": 0, "responses_ok": 0, "entities": 0} for t, s in THEMES.items()}

    for slug in DOMESTIC_SLUGS:
        theme = SLUG_THEME[slug]
        r = results.get(slug)
        if not r or not r.get("responses"):
            unmeasured.append({"slug": slug, "theme": theme})
            tot["questions_unmeasured"] += 1
            per_q.append({"slug": slug, "theme": theme, "measured": False, "week_start": None})
            continue
        tot["questions_measured"] += 1
        per_theme[theme]["questions_measured"] += 1
        q = r["question"]
        qrec = {"slug": slug, "theme": theme, "text": q.get("text"), "measured": True,
                "week_start": r.get("week_start"), "responses_total": len(r["responses"]), "responses_ok": 0,
                "aed_direct": 0, "cpr": 0, "cardiac_emergency": 0, "evidence": [],
                "entity_count": len(r.get("entities") or [])}
        for resp in r["responses"]:
            tot["responses_total"] += 1
            if resp.get("status") != "ok" or not (resp.get("response_text") or "").strip():
                continue
            tot["responses_ok"] += 1
            qrec["responses_ok"] += 1
            per_theme[theme]["responses_ok"] += 1
            clean = strip_urls(resp.get("response_text") or "")
            text_lens.append(len(clean))
            mid = resp.get("model_id") or "unknown"
            per_model.setdefault(mid, {"responses": 0, "chars": 0})
            per_model[mid]["responses"] += 1
            per_model[mid]["chars"] += len(clean)
            for bk, brx in BROAD_TERMS.items():
                if brx.search(clean):
                    broad[bk] += 1
            hit_any = False
            for key in ("aed_direct", "cpr", "cardiac_emergency"):
                ms = list(TERMS[key].finditer(clean))
                if ms:
                    hit_any = True
                    qrec[key] += 1
                    tot[f"responses_{key}"] += 1
                    tot[f"{key}_occurrences"] += len(ms)
                    for m in ms[:5]:
                        qrec["evidence"].append({"term": key, "model": resp.get("model_id"), "match": m.group(0),
                                                 "quote": snippet(clean, m)})
            if hit_any:
                tot["responses_any_emergency_term"] += 1
        for e in r.get("entities") or []:
            eid = e.get("id")
            if eid:
                all_entities.setdefault(eid, {"id": eid, "slug": e.get("slug"), "name": e.get("name"), "questions": set(), "themes": set()})
                all_entities[eid]["questions"].add(slug)
                all_entities[eid]["themes"].add(theme)
        per_q.append(qrec)

    for v in all_entities.values():
        for t in v["themes"]:
            per_theme[t]["entities"] += 1

    q_with_aed = sum(1 for x in per_q if x.get("aed_direct", 0) > 0)
    q_with_cpr = sum(1 for x in per_q if x.get("cpr", 0) > 0)
    q_with_cardiac = sum(1 for x in per_q if x.get("cardiac_emergency", 0) > 0)
    q_with_any = sum(1 for x in per_q if (x.get("aed_direct", 0) + x.get("cpr", 0) + x.get("cardiac_emergency", 0)) > 0)

    ents = [{"id": v["id"], "slug": v["slug"], "name": v["name"], "question_count": len(v["questions"]),
             "themes": sorted(v["themes"]), "questions": sorted(v["questions"])} for v in all_entities.values()]

    week = sorted({(m or {}).get("week_start") for _, m in metas if (m or {}).get("week_start")})
    out = {
        "measured_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "source": "GenRank.com API v2 GET /api/v2/questions/results (language=ko, 32 domestic place-recommendation questions)",
        "api_meta": metas[-1][1] if metas else {},
        "weeks_seen": week,
        "week_start": week[-1] if week else None,
        "raw_responses_weekly_file": f"data/genrank/{week[-1] if week else 'unknown'}/questions_results.json",
        "raw_api_cache_dir": "data/genrank_raw/",
        "methodology_version": (metas[-1][1] or {}).get("methodology_version") if metas else None,
        "term_definitions": {
            "aed_direct": TERMS["aed_direct"].pattern,
            "cpr": TERMS["cpr"].pattern,
            "cardiac_emergency": TERMS["cardiac_emergency"].pattern,
            "rule": "URL·도메인·마크다운 링크 주소를 지운 response_text 에서 정규식 finditer 로 센다. 응답 1건에 여러 번 나와도 '그 응답이 언급했다'는 1로 센다.",
        },
        "totals": {
            **tot,
            "questions_with_aed_direct": q_with_aed,
            "questions_with_cpr": q_with_cpr,
            "questions_with_cardiac_emergency": q_with_cardiac,
            "questions_with_any": q_with_any,
            "unique_entities": len(ents),
        },
        "headline": {
            "ai_answers_total": tot["responses_ok"],
            "ai_answers_mentioning_aed_direct": tot["responses_aed_direct"],
            "ai_answers_mentioning_cpr": tot["responses_cpr"],
            "ai_answers_mentioning_cardiac_emergency": tot["responses_cardiac_emergency"],
            "ai_answers_any_emergency_term": tot["responses_any_emergency_term"],
            "questions_measured": tot["questions_measured"],
        },
        "broad_context_responses": {"definition": {k: v.pattern for k, v in BROAD_TERMS.items()}, "responses_with_term": broad},
        "per_theme": per_theme,
        "per_model": per_model,
        "response_text_length": {"min": min(text_lens) if text_lens else 0,
                                 "mean": round(sum(text_lens) / len(text_lens)) if text_lens else 0,
                                 "max": max(text_lens) if text_lens else 0},
        "unmeasured_active_questions": unmeasured,
        "questions": per_q,
        "entities": sorted(ents, key=lambda x: (-x["question_count"], x["name"] or "")),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["totals"], ensure_ascii=False, indent=1))
    print("headline:", json.dumps(out["headline"], ensure_ascii=False))
    print("broad:", json.dumps(broad, ensure_ascii=False))
    print("per_theme:", json.dumps(per_theme, ensure_ascii=False))
    print("unmeasured:", json.dumps(unmeasured, ensure_ascii=False))
    hits = [x for x in per_q if x.get("measured") and (x["aed_direct"] or x["cpr"] or x["cardiac_emergency"])]
    print("HITS:", len(hits))
    for x in hits[:10]:
        print("HIT", x["slug"], x["aed_direct"], x["cpr"], x["cardiac_emergency"], json.dumps(x["evidence"][:2], ensure_ascii=False))


if __name__ == "__main__":
    main()

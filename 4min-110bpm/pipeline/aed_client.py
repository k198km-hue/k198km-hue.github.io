#!/usr/bin/env python3
"""국립중앙의료원 전국 AED API(data.go.kr 15000652) 수집 — 빌드 타임 전용.

사용:
  python3 pipeline/aed_client.py --check            # 키 존재 여부만 확인(키는 출력하지 않음)
  python3 pipeline/aed_client.py --fetch            # getAedFullDown 전체 페이지 → data/aed/aed_snapshot.json
  python3 pipeline/aed_client.py --stats            # 저장된 스냅샷 통계만 리포트

키: 환경변수 DATA_GO_KR_KEY 또는 ~/.config/aed.env (DATA_GO_KR_KEY=...). 값은 절대 출력/저장하지 않는다.
키가 없으면 네트워크 호출 없이 안내 문구와 함께 종료코드 2 로 끝난다.

캐시·재개(D2): 페이지 원문 XML 을 data/aed/cache/page_{page}_{rows}.xml 에 저장한다(응답에는 키가 없다).
다시 실행하면 이미 받은 페이지는 다시 요청하지 않고 남은 페이지만 받는다. 데이터 갱신이 필요하면
--fresh 를 붙여 캐시를 무시하고 다시 받는다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
AED_DIR = ROOT / "data" / "aed"
CACHE_DIR = AED_DIR / "cache"
OUT_SNAP = AED_DIR / "aed_snapshot.json"
OUT_META = AED_DIR / "aed_meta.json"
BASE = "https://apis.data.go.kr/B552657/AEDInfoInqireService"
KST = timezone(timedelta(hours=9))
UA = "4min-110bpm-build/1.0 (GenRank contest entry 0993; AED nearest lookup research)"

HOUR_FIELDS = ["monSttTme", "monEndTme", "tueSttTme", "tueEndTme", "wedSttTme", "wedEndTme",
               "thuSttTme", "thuEndTme", "friSttTme", "friEndTme", "satSttTme", "satEndTme",
               "sunSttTme", "sunEndTme", "holSttTme", "holEndTme"]
YON_FIELDS = ["sunFrtYon", "sunScdYon", "sunThiYon", "sunFurYon", "sunFifYon"]
DAY_PAIRS = [("monSttTme", "monEndTme", "월"), ("tueSttTme", "tueEndTme", "화"), ("wedSttTme", "wedEndTme", "수"),
             ("thuSttTme", "thuEndTme", "목"), ("friSttTme", "friEndTme", "금"), ("satSttTme", "satEndTme", "토"),
             ("sunSttTme", "sunEndTme", "일"), ("holSttTme", "holEndTme", "공휴일")]


def load_key() -> str:
    k = os.environ.get("DATA_GO_KR_KEY", "").strip()
    if k:
        return k
    p = Path.home() / ".config" / "aed.env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("DATA_GO_KR_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def parse_items(xml_text: str) -> tuple[list[dict], dict]:
    root = ET.fromstring(xml_text)
    header = {}
    body = {}
    items = []
    for el in root:
        name = _strip_ns(el.tag)
        if name == "header":
            for c in el:
                header[_strip_ns(c.tag)] = (c.text or "").strip()
        elif name == "body":
            for c in el:
                cn = _strip_ns(c.tag)
                if cn == "items":
                    for item in c:
                        rec = {}
                        for f in item:
                            rec[_strip_ns(f.tag)] = (f.text or "").strip()
                        if rec:
                            items.append(rec)
                else:
                    body[cn] = (c.text or "").strip()
    return items, {"header": header, "body": body}


def call_xml(op: str, params: dict, key: str, timeout: int = 40) -> str:
    """serviceKey 는 Encoding 키가 아니어도(순수 64자) URL 에 그대로 붙인다(requests 재인코딩 방지)."""
    q = urllib.parse.urlencode(params)
    url = f"{BASE}/{op}?serviceKey={key}" + (f"&{q}" if q else "")
    r = requests.get(url, timeout=timeout, headers={"User-Agent": UA})
    if r.status_code != 200:
        raise RuntimeError(f"AED API HTTP {r.status_code}: {r.text[:200]}")
    return r.text


def call(op: str, params: dict, key: str, timeout: int = 40) -> tuple[list[dict], dict]:
    items, meta = parse_items(call_xml(op, params, key, timeout))
    rc = meta["header"].get("resultCode")
    if rc not in ("00", "0", None):
        raise RuntimeError(f"AED API resultCode={rc} {meta['header'].get('resultMsg')}")
    return [i for i in items if i], meta


def valid_coord(lat: str, lon: str) -> bool:
    try:
        a, b = float(lat), float(lon)
    except (TypeError, ValueError):
        return False
    return 33.0 <= a <= 39.2 and 124.0 <= b <= 132.5


def hours_variant(rec: dict) -> str | None:
    """운영시간 필드를 요약 판정한다.

    반환값:
      "24h_0000_2400"  월~일·공휴일 모두 00:00~24:00 으로 등록
      "24h_0000_2359"  월~일·공휴일 모두 00:00~23:59 로 등록 (24시간 변형 표기 — D2 보정)
      "none"           운영시간 필드가 모두 비어 있음 (결측)
      "other"          그 밖의 운영시간(부분 입력 포함)
      None             필드 자체가 없음(구버전 응답)
    """
    vals = {f: (rec.get(f) or "").strip() for f in HOUR_FIELDS}
    if not any(vals.values()):
        if not any(f in rec for f in HOUR_FIELDS):
            return None
        return "none"
    starts = [vals[s] for s, _, _ in DAY_PAIRS]
    ends = [vals[e] for _, e, _ in DAY_PAIRS]
    if all(v == "0000" for v in starts) and all(v == "2400" for v in ends):
        return "24h_0000_2400"
    if all(v == "0000" for v in starts) and all(v == "2359" for v in ends):
        return "24h_0000_2359"
    return "other"


def is_hours_24h(rec: dict) -> bool | None:
    """0000~2400 뿐 아니라 0000~2359(24시간 변형 표기)도 24시간으로 판정한다."""
    v = hours_variant(rec)
    if v is None:
        return None
    return v in ("24h_0000_2400", "24h_0000_2359")


def hours_text(rec: dict) -> str:
    """화면에 그대로 보여 줄 운영시간 원문 요약. 지어내지 않고 등록값만 적는다."""
    v = hours_variant(rec)
    if v == "24h_0000_2400":
        return "24시간으로 등록(월~일·공휴일 0000~2400)"
    if v == "24h_0000_2359":
        return "24시간으로 등록(월~일·공휴일 0000~2359)"
    if v in ("none", None):
        return "운영시간 정보 없음"
    parts = []
    for s, e, label in DAY_PAIRS:
        a, b = (rec.get(s) or "").strip(), (rec.get(e) or "").strip()
        if a and b:
            parts.append(f"{label} {a[:2]}:{a[2:]}–{b[:2]}:{b[2:]}")
    return " / ".join(parts) if parts else "운영시간 정보 없음"


def normalize(rec: dict) -> dict:
    """가이드 필드명(소문자 wgs84lon 등)과 페이지 필드명(wgs84Lon 등)을 하나로 맞춘다."""
    g = lambda *names: next((rec[n] for n in names if rec.get(n)), "")
    out = {
        "serial": g("serialSeq", "SERIAL_NUM", "serialseq"),
        "org": g("org"),
        "place": g("buildPlace", "buildplace"),
        "address": g("buildAddress", "buildaddress"),
        "sido": g("sido"),
        "gugun": g("gugun"),
        "lat": g("wgs84Lat", "wgs84lat"),
        "lon": g("wgs84Lon", "wgs84lon"),
        "managerTel": g("managerTel", "managertel"),
        "clerkTel": g("clerkTel", "clerktel"),
        "model": g("model"),
        "mfg": g("mfg"),
        "hours_raw": {f: rec.get(f) or rec.get(f.lower(), "") for f in HOUR_FIELDS},
        "yon_raw": {f: rec.get(f) or rec.get(f.lower(), "") for f in YON_FIELDS},
    }
    out["hours_variant"] = hours_variant(out["hours_raw"])
    out["hours_24h"] = out["hours_variant"] in ("24h_0000_2400", "24h_0000_2359")
    out["hours_text"] = hours_text(out["hours_raw"])
    return out


def build_stats(items: list[dict], total: int, pages: int, skipped_coord: int, skipped_dupe: int,
                fetch_seconds: float | None, ts: str, rows_per_page: int) -> dict:
    n = len(items)
    vars_ = {}
    for it in items:
        k = it.get("hours_variant") or "unknown"
        vars_[k] = vars_.get(k, 0) + 1
    h24 = vars_.get("24h_0000_2400", 0) + vars_.get("24h_0000_2359", 0)
    none_or_unknown = vars_.get("none", 0) + vars_.get("unknown", 0)
    return {
        "fetched_at_kst": ts,
        "source": "data.go.kr 15000652 국립중앙의료원_전국 자동심장충격기(AED) 정보 조회 서비스 / getAedFullDown",
        "totalCount": total,
        "pages": pages,
        "numOfRows": rows_per_page,
        "items_received": n + skipped_coord + skipped_dupe,
        "valid": n,
        "skipped_no_coord": skipped_coord,
        "skipped_duplicate_serial": skipped_dupe,
        "coord_valid_ratio": round(n / total, 4) if total else None,
        "hours_24h_count": h24,
        "hours_24h_ratio_of_valid": round(h24 / n, 4) if n else None,
        "hours_variants": vars_,
        "hours_missing_or_unknown": none_or_unknown,
        "hours_missing_ratio_of_valid": round(none_or_unknown / n, 4) if n else None,
        "hours_fields_present": bool(any(any(i["hours_raw"].values()) for i in items)),
        "fetch_seconds": round(fetch_seconds, 1) if fetch_seconds is not None else None,
    }


def fetch_all(key: str, num_rows: int = 500, sleep_s: float = 0.3, fresh: bool = False,
              max_pages: int | None = None, max_seconds: float | None = None) -> dict:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tot_path = CACHE_DIR / "_total.json"
    total = 0
    if not fresh and tot_path.exists():
        try:
            saved = json.loads(tot_path.read_text(encoding="utf-8"))
            if saved.get("numOfRows") == num_rows:
                total = int(saved.get("totalCount") or 0)
        except Exception:
            total = 0
    if total <= 0:
        _, meta = call("getAedFullDown", {"pageNo": 1, "numOfRows": 1}, key)
        total = int(meta["body"].get("totalCount") or "0")
        if total <= 0:
            raise RuntimeError("AED API totalCount=0 또는 응답 형식이 다릅니다: " + json.dumps(meta, ensure_ascii=False)[:300])
        tot_path.write_text(json.dumps({"totalCount": total, "numOfRows": num_rows,
                                        "checked_at_kst": datetime.now(KST).isoformat(timespec="seconds")}), encoding="utf-8")
    pages = (total + num_rows - 1) // num_rows
    last = pages if max_pages is None else min(pages, max_pages)
    fetched_now = 0
    for p in range(1, last + 1):
        cpath = CACHE_DIR / f"page_{p:04d}_{num_rows}.xml"
        if fresh or not cpath.exists() or cpath.stat().st_size < 200:
            if max_seconds is not None and (time.time() - t0) > max_seconds:
                break
            xml = call_xml("getAedFullDown", {"pageNo": p, "numOfRows": num_rows}, key)
            # 헤더 resultCode 를 매번 확인
            _, pm = parse_items(xml)
            rc = pm["header"].get("resultCode")
            if rc not in ("00", "0", None):
                raise RuntimeError(f"AED API page {p} resultCode={rc} {pm['header'].get('resultMsg')}")
            cpath.write_text(xml, encoding="utf-8")
            fetched_now += 1
            time.sleep(sleep_s)

    # 캐시에서 조립(아직 안 받은 페이지가 있으면 partial 로 표시)
    have = [p for p in range(1, pages + 1) if (CACHE_DIR / f"page_{p:04d}_{num_rows}.xml").exists()]
    if len(have) < pages:
        return {"partial": True, "totalCount": total, "pages": pages, "pages_cached": len(have),
                "pages_fetched_this_run": fetched_now, "remaining": pages - len(have),
                "elapsed_s": round(time.time() - t0, 1)}

    all_items, skipped_coord = [], 0
    for p in range(1, pages + 1):
        xml = (CACHE_DIR / f"page_{p:04d}_{num_rows}.xml").read_text(encoding="utf-8")
        page_items, _ = parse_items(xml)
        for rec in page_items:
            if not rec:
                continue
            n = normalize(rec)
            if not valid_coord(n["lat"], n["lon"]):
                skipped_coord += 1
                continue
            all_items.append(n)
    seen, dedup, skipped_dupe = set(), [], 0
    for n in all_items:
        k = n["serial"] or f'{n["org"]}|{n["place"]}|{n["lat"]}|{n["lon"]}'
        if k in seen:
            skipped_dupe += 1
            continue
        seen.add(k)
        dedup.append(n)
    ts = datetime.now(KST).isoformat(timespec="seconds")
    OUT_SNAP.parent.mkdir(parents=True, exist_ok=True)
    OUT_SNAP.write_text(json.dumps({"fetched_at_kst": ts, "source": "data.go.kr 15000652 getAedFullDown",
                                    "totalCount": total, "aed": dedup}, ensure_ascii=False), encoding="utf-8")
    meta = build_stats(dedup, total, pages, skipped_coord, skipped_dupe, time.time() - t0, ts, num_rows)
    OUT_META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return meta


def stats_from_snapshot() -> dict:
    snap = json.loads(OUT_SNAP.read_text(encoding="utf-8"))
    items = snap["aed"]
    meta = json.loads(OUT_META.read_text(encoding="utf-8")) if OUT_META.exists() else {}
    tot = snap.get("totalCount", len(items))
    meta["recomputed_valid"] = len(items)
    meta["recomputed_hours_24h"] = sum(1 for i in items if i.get("hours_24h"))
    meta["recomputed_hours_24h_ratio"] = round(meta["recomputed_hours_24h"] / len(items), 4) if items else None
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--rows", type=int, default=500)
    ap.add_argument("--sleep", type=float, default=0.3)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--max-seconds", type=float, default=None, help="이번 실행에서 새로 받을 최대 시간(초). 남으면 재실행으로 이어 받는다")
    a = ap.parse_args()
    if a.stats:
        print(json.dumps(stats_from_snapshot(), ensure_ascii=False, indent=1))
        return 0
    key = load_key()
    if a.check:
        print("DATA_GO_KR_KEY:", "present" if key else "missing")
        return 0 if key else 2
    if a.fetch:
        if not key:
            print("DATA_GO_KR_KEY 없음 — data.go.kr 15000652 활용신청·키 발급 후 "
                  "환경변수 DATA_GO_KR_KEY 또는 ~/.config/aed.env 에 넣어 주세요. (네트워크 호출 안 함)")
            return 2
        res = fetch_all(key, num_rows=a.rows, sleep_s=a.sleep, fresh=a.fresh, max_seconds=a.max_seconds)
        print(json.dumps(res, ensure_ascii=False))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())

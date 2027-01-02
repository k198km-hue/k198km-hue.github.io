"""GenRank API v2 최소 클라이언트 — 빌드 타임 전용.

- 모든 요청은 https://www.genrank.com/api/v2 아래로 나간다 (아래 BASE).
  예) GET https://www.genrank.com/api/v2/runs?language=ko&weeks=3
      GET https://www.genrank.com/api/v2/categories?language=ko&limit=1000
      GET https://www.genrank.com/api/v2/categories/{key}/questions?language=ko&limit=200
      GET https://www.genrank.com/api/v2/questions/results?language=ko&slugs=<질문 slug 32개>
  헤더: Authorization: Bearer $GENRANK_API_KEY — 키는 환경변수 GENRANK_API_KEY 또는
  ~/.config/genrank.env 에서만 읽고 절대 출력/저장하지 않는다.
- 응답은 해시 캐시(data/genrank_raw/<sha1>.json)에 남겨 반복 호출로 한도를 쓰지 않는다.
- 실제 응답 발췌: data/genrank_api_sample.json (week_start 2026-12-27 · methodology 7.3)
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE = "https://www.genrank.com/api/v2"
ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "genrank_raw"
UA = "4min-110bpm-research/1.0 (GenRank contest entry 0993)"


def _load_key() -> str:
    k = os.environ.get("GENRANK_API_KEY", "").strip()
    if k:
        return k
    p = Path.home() / ".config" / "genrank.env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("GENRANK_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("GENRANK_API_KEY not set")


class GenRankClient:
    def __init__(self, min_interval: float = 2.5):
        self.key = _load_key()
        self.s = requests.Session()
        self.s.headers.update(
            {
                "Authorization": f"Bearer {self.key}",
                "User-Agent": UA,
                "Accept": "application/json",
            }
        )
        self.min_interval = min_interval
        self.last = 0.0
        self.state_file = CACHE / "_state.json"
        CACHE.mkdir(parents=True, exist_ok=True)
        self.state = json.loads(self.state_file.read_text()) if self.state_file.exists() else {}

    def get(self, path: str, params: dict | None = None, use_cache: bool = True):
        params = dict(params or {})
        params.setdefault("language", "ko")
        q = urllib.parse.urlencode(sorted(params.items()))
        key = hashlib.sha1(f"{path}?{q}".encode()).hexdigest()
        f = CACHE / f"{key}.json"
        meta = CACHE / f"{key}.meta.json"
        if use_cache and f.exists():
            return json.loads(f.read_text())
        for attempt in range(4):
            gap = self.last + self.min_interval - time.time()
            if gap > 0:
                time.sleep(gap)
            url = BASE + path  # 예: https://www.genrank.com/api/v2/questions/results
            r = self.s.get(url, params=params, timeout=45)
            self.last = time.time()
            self.state["last_call"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            for hk, sk in (
                ("x-quota-remaining", "quota_remaining"),
                ("x-quota-limit", "quota_limit"),
                ("x-quota-month-remaining", "quota_month_remaining"),
            ):
                if r.headers.get(hk) is not None:
                    try:
                        self.state[sk] = int(r.headers[hk])
                    except ValueError:
                        pass
            self.state_file.write_text(json.dumps(self.state, ensure_ascii=False, indent=1))
            if r.status_code == 200:
                d = r.json()
                f.write_text(json.dumps(d, ensure_ascii=False))
                meta.write_text(
                    json.dumps(
                        {"path": path, "params": params, "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
                        ensure_ascii=False,
                    )
                )
                return d
            if r.status_code == 429:
                ra = int(r.headers.get("Retry-After") or 10)
                time.sleep(min(ra + 1, 70))
                continue
            if r.status_code >= 500:
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(f"GenRank {r.status_code} {path}: {r.text[:200]}")
        raise RuntimeError(f"GenRank request failed {path}")

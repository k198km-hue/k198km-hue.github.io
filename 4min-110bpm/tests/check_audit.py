#!/usr/bin/env python3
"""D1 골격 자체 검사 — audit 수치 재현 + 키 노출 0 + 프로토타입 필수 요소."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
audit = json.loads((ROOT / "data" / "genrank_real_audit.json").read_text(encoding="utf-8"))
week = audit["week_start"]
weekly = json.loads((ROOT / "data" / "genrank" / week / "questions_results.json").read_text(encoding="utf-8"))

fails = []
# 1) 주별 응답에서 다시 세어 audit.headline 과 일치하는지
URL_RE = re.compile(r"\[([^\]]*)\]\((?:[^)]*)\)|https?://\S+|www\.\S+")
AED_RE = re.compile(r"AED|자동\s?심장\s?충격기|심장\s?충격기|제세동기", re.I)
n_resp = n_aed = 0
for q in weekly["questions"]:
    for r in q["responses"]:
        if r.get("status") != "ok" or not (r.get("response_text") or "").strip():
            continue
        n_resp += 1
        txt = URL_RE.sub(lambda m: m.group(1) if m.group(1) is not None else " ", r["response_text"])
        if AED_RE.search(txt):
            n_aed += 1
h = audit["headline"]
if n_resp != h["ai_answers_total"]:
    fails.append(f"responses {n_resp} != headline {h['ai_answers_total']}")
if n_aed != h["ai_answers_mentioning_aed_direct"] or n_aed != 0:
    fails.append(f"aed mentions {n_aed} != headline {h['ai_answers_mentioning_aed_direct']} (expected 0)")
if audit["totals"]["questions_measured"] != 28 or n_resp != 168:
    fails.append(f"expected 28 questions / 168 answers, got {audit['totals']['questions_measured']} / {n_resp}")
if len(audit["unmeasured_active_questions"]) != 4:
    fails.append("expected 4 unmeasured active questions")

# 2) 키 노출 0 (사이트·문서·산출 데이터)
key_pat = re.compile(r"grk_[A-Za-z0-9]{8,}|serviceKey=[0-9A-Za-z%]{16,}|DATA_GO_KR_KEY=[^\s<]{8,}|GENRANK_API_KEY=[^\s<]{8,}")
scan = [ROOT / "README.md", ROOT / "site" / "prototype.html"]
scan += list((ROOT / "docs").glob("*.md"))
scan += [ROOT / "data" / "genrank_real_audit.json", ROOT / "data" / "genrank" / "questions_index.json",
         ROOT / "data" / "genrank" / week / "questions_results.json", ROOT / "data" / "aed" / "aed_api_spec.json",
         ROOT / "data" / "aed" / "api_probe_2027-01-01.txt"]
for p in scan:
    if not p.exists():
        fails.append(f"missing {p.relative_to(ROOT)}")
        continue
    t = p.read_text(encoding="utf-8", errors="ignore")
    if key_pat.search(t):
        fails.append(f"key-like string found in {p.relative_to(ROOT)}")

# 3) 프로토타입 필수 요소
proto = (ROOT / "site" / "prototype.html").read_text(encoding="utf-8") if (ROOT / "site" / "prototype.html").exists() else ""
for needle in ["110", "480", "4:00", "navigator.vibrate", "DeviceMotionEvent", "tel:119", "119가 먼저"]:
    if needle not in proto:
        fails.append(f"prototype missing {needle}")
for bad in ["gradient", "😀", "🔥"]:
    if bad.lower() in proto.lower():
        fails.append(f"prototype contains forbidden token {bad}")

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print(f"OK — {audit['totals']['questions_measured']} questions / {n_resp} answers / AED {n_aed} / entities {audit['totals']['unique_entities']}")

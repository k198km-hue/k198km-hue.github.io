# 4분 110박자 — GenRank.com 개발 트랙 0993 제출 작품 (참가번호 0993 · 김남진)

**「4분 110박자」** — AI 6곳이 추천한 국내 장소 300곳. 그곳에서 누군가 쓰러지면 4분(480걸음) 안에 뛰어갈 자동심장충격기(AED)는 어디에 있고, 나는 몇 걸음인지 보여 주는 무료 정적 웹앱입니다. 첫 화면에서 **[110박자 시작]** 을 누르면 4:00 타이머와 480걸음 게이지가 함께 줄고 110회/분 가슴압박 리듬이 울립니다.

| 항목 | 주소 |
|---|---|
| 라이브 (로그인 없이 열림) | https://k198km-hue.github.io/4min-110bpm/ |
| 시연 영상 (1:16 · 공개 · 한국어 자막) | https://youtu.be/qNUOJW6Z7EA |
| 작품 폴더 (배포본 468쪽 + 빌드 원본) | https://github.com/k198km-hue/k198km-hue.github.io/tree/main/4min-110bpm |
| 전체 문서 | [`4min-110bpm/README.md`](4min-110bpm/README.md) |
| 시연 영상 패키지·스크립트 | [`4min-110bpm/demo/README.md`](4min-110bpm/demo/README.md) |

> 이 저장소는 GitHub Pages 허브(`k198km-hue.github.io`)이고, **이번에 제출한 작품은 `4min-110bpm/` 폴더**에 있습니다. 아래 「허브 서비스」는 이전부터 운영하던 다른 무료 서비스입니다.

## GenRank.com API 사용 — 어디서 어떻게 부르는가

- **베이스 URL**: `https://www.genrank.com/api/v2`
- **클라이언트 코드**: [`4min-110bpm/pipeline/gr_client.py`](4min-110bpm/pipeline/gr_client.py) — `BASE = "https://www.genrank.com/api/v2"`, `GenRankClient.get(path)` 가 `requests.Session.get(BASE + path, params=…)` 로 호출, 헤더 `Authorization: Bearer $GENRANK_API_KEY` (키는 환경변수 `GENRANK_API_KEY` 또는 `~/.config/genrank.env` 에서만 읽고 저장소·화면·영상에 없음)
- **수집 코드**: [`4min-110bpm/pipeline/fetch_genrank.py`](4min-110bpm/pipeline/fetch_genrank.py) — 빌드 타임에 실행하고 응답을 캐시합니다(방문자 브라우저는 외부 API를 부르지 않음)

| 호출하는 GenRank.com API v2 엔드포인트 (모두 GET) | 쓰는 곳 |
|---|---|
| `https://www.genrank.com/api/v2/runs?language=ko&weeks=3` | 측정 주 확정 (`status=completed`, `week_start=2026-12-27`) |
| `https://www.genrank.com/api/v2/categories?language=ko&limit=1000` | 카테고리 목록 |
| `https://www.genrank.com/api/v2/categories/{key}/questions?language=ko&limit=200` | 질문 메타·slug 32개 (8개 카테고리 키) |
| `https://www.genrank.com/api/v2/questions/results?language=ko&slugs=<질문 slug 32개>` | AI 6곳 원문 답 168편·엔티티 1,750개 |

- **실제 API 응답 발췌(비밀값 없음)**: [`4min-110bpm/data/genrank_api_sample.json`](4min-110bpm/data/genrank_api_sample.json) — `sample_request.url = "https://www.genrank.com/api/v2/questions/results"`, `sample_response_meta.week_start = "2026-12-27"`, `methodology_version = "7.3"`, `generated_at = "2027-01-01T09:30:46.018Z"`, 모델 6곳(Claude Haiku 5.5·Gemini 3.5 Flash-Lite·GPT-6 Luna·Google AI Overviews·Naver AI Tab·Naver AI Briefing), `response_text` 원문 일부
- **감사 결과 원문**: [`4min-110bpm/data/genrank_real_audit.json`](4min-110bpm/data/genrank_real_audit.json) — 국내 장소 질문 28개 · AI 답 **168편 중 AED·자동심장충격기·심폐소생술·응급·심장·119·병원 0편** · 엔티티 1,750개
- **공공데이터**: 국립중앙의료원 전국 자동심장충격기(AED) 정보 조회 서비스(data.go.kr 15000652) `getAedFullDown` 128페이지 **63,718건** 전수 수집 → 300곳 최근접 AED 계산(4분 안 145곳 · 밖 155곳, 가장 먼 독도 154,143걸음·88.93km) → [`4min-110bpm/data/places.json`](4min-110bpm/data/places.json)
- **화면의 사용처**: 첫 화면 finding 상자 "AI 답 168편 중 AED 언급 0편"(옆에 `GenRank 질문 원문`·`GenRank 엔티티` 링크) · `#gap` 145곳/155곳(GenRank 카테고리·질문 링크) · 머리말 `GenRank 2026-12-27 주 측정 · 출처 GenRank.com` · 장소 300쪽마다 `GenRank 엔티티 {이름}`·`GenRank 질문` 링크 · 질문 28쪽·테마 8쪽·지역 128쪽에도 원문 링크

## 실행 방법 (재현)

```bash
cd 4min-110bpm
pip install -r requirements.txt          # pillow, requests
export GENRANK_API_KEY=…                 # GenRank.com API 키 (저장소에 없음)
export DATA_GO_KR_KEY=…                  # data.go.kr 15000652 일반 인증키 (저장소에 없음)
python3 pipeline/fetch_genrank.py && python3 pipeline/audit.py      # GenRank API → 감사(질문 28·답 168·AED 0편)
python3 pipeline/aed_client.py --fetch --rows 500 --sleep 0.3        # 전국 AED 63,718건 (128페이지)
python3 pipeline/places.py --geocode && python3 pipeline/places.py --refine && python3 pipeline/places.py --finalize
python3 pipeline/build.py                # 정적 468쪽 + OG 468장 → site/dist/
python3 tests/check_build.py && python3 tests/check_audit.py
node tests/build_logic_test.mjs && node tests/prototype_logic_test.mjs
python3 -m http.server 8000 --directory site/dist   # http://localhost:8000/ , /?state=error
```

## 상태 화면 7종 — 주소로 바로 확인 (같은 페이지가 실제로 상태를 바꿈)

`https://k198km-hue.github.io/4min-110bpm/?state=error` — AED 목록 실패: 화면 맨 위에 「AED 목록을 받지 못했습니다. 지금은 119에 신고가 먼저입니다.」 + 「마지막 성공 자료: 2027-01-01」 + [다시 받기]
`?state=slow4` 「기기 목록을 불러오는 중입니다.」 · `?state=slow8` 「연결이 느립니다. 저장한 목록으로 보여 드립니다.」 · `?state=empty` 「이번 주 AI가 추천한 이 지역의 장소가 없습니다.」 · `?state=noaded` 「4분(480걸음) 안에 AED가 없습니다. 가장 가까운 기기는 …km — 그때는 119가 먼저입니다.」 + [119 전화 걸기] · `?state=done` 0:00 · 「4분이 지났습니다. 이제는 119가 먼저입니다.」 + [119 전화 걸기] · `?state=denied` 「위치를 켜지 않아도 장소 이름으로 찾을 수 있습니다.」

구현: [`4min-110bpm/site/assets/app.js`](4min-110bpm/site/assets/app.js) `applyState()` 가 `#state-slot` 맨 앞에 안내를 넣음 · 테스트 `tests/build_logic_test.mjs` 가 7종 문구·동작 실행 검사.

## 휴대폰·화면 폭 실측 (2027-01-02, 라이브 페이지 실브라우저)

| 뷰포트 폭 | 320px | 360px | 390px | 430px | 768px | 1440px |
|---|---:|---:|---:|---:|---:|---:|
| 가로 넘침 (scrollWidth − clientWidth) | 0 | 0 | 0 | 0 | 0 | 0 |

- 390×844 휴대폰 캡처: [`4min-110bpm/demo/_src/mobile/m_home.png`](4min-110bpm/demo/_src/mobile/m_home.png) · `m_running.png` · `m_place.png` · 12컷 검수 시트 [`4min-110bpm/demo/contact_sheet.jpg`](4min-110bpm/demo/contact_sheet.jpg) · 1920×945 캡처 [`4min-110bpm/docs/screens/`](4min-110bpm/docs/screens/)
- 360~390px에서 헤더 브랜드가 두 줄로 접히던 문제 수정(`white-space:nowrap`) → 390px에서 한 줄
- 다시 찾아올 이유: 첫 화면·장소 페이지의 **[저장]** 버튼 → `localStorage`(`4min110:{장소}`)에만 남고 첫 화면 **「저장한 장소」** 섹션에 걸음 수와 함께 다시 표시(서버 전송 없음)
- 구조·검수·한계 정리: [`4min-110bpm/README.md`](4min-110bpm/README.md) · 정적 페이지 468쪽(+404) · OG 468장(1200×630) · `sitemap.xml` 468 URL · 상태 7종 · API 키 0건(전수 스캔)

## 출처·면책

출처: GenRank.com (2026-12-27 주 측정, 방법론 7.3 — AI가 답한 횟수·순위 사실이며 품질 평가·추천·보증이 아닙니다). AED 위치·운영시간: 국립중앙의료원 전국 자동심장충격기(AED) 정보(data.go.kr 15000652) — 참고용이며 실제 운영과 다를 수 있습니다. 장소 좌표 © OpenStreetMap contributors (Nominatim, ODbL). 계산 가정: 보행 우회 보정 ×1.3 · 보폭 0.75m · 120걸음/분 → 4분 = 480걸음 = 360m 보행 = 직선 276.9m. 응급 시 119 우선, 이 화면은 설치 위치 참고 정보이며 의학적 조언이 아닙니다. 코드 라이선스 MIT.

---

## 허브 서비스 (이전부터 운영 중인 다른 무료 서비스)

- 여행 전 날씨 확인하세요 — https://k198km-hue.github.io/trip-weather/
- RateFlow — https://k198km-hue.github.io/rateflow/
- RateCheck — https://k198km-hue.github.io/ratecheck/

`index.html`의 `<head>`에 네이버 서치어드바이저 소유확인 메타태그가 들어 있습니다.
GitHub Pages(Deploy from a branch: `main` / root)로 배포됩니다.

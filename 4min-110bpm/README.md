# 4분 110박자 — AI가 추천한 그곳, 심정지가 오면 가장 가까운 자동심장충격기까지

> **상태: D1~D5 완료 (2027-01-01).** 전국 AED 63,718건 실수집 · AI 추천 장소 300곳 좌표·최근접 AED 계산 · 정적 사이트 468쪽 전체 빌드 · 자체 전수 검수 통과 · **GitHub Pages 공개 배포 완료** · 실브라우저(Chrome) 라이브 검수·스크린샷 6장·폭별 실측 완료.
> **라이브**: https://k198km-hue.github.io/4min-110bpm/ — **공개 저장소(배포본+빌드 원본)**: https://github.com/k198km-hue/k198km-hue.github.io/tree/main/4min-110bpm (배포본 468쪽은 폴더 루트에, 빌드 원본 `pipeline/`·`tests/`·`site/assets/`·`data/`·`docs/` 도 같은 폴더에 공개). 지출 0원.
> **시연 영상(2027-01-02)**: https://youtu.be/qNUOJW6Z7EA — 1920×1080 · 25fps · 1:17 · 공개(Public) · 한국어 자막 트랙 · 커스텀 썸네일. 제작 원본은 `demo/`.
> **GenRank `0993` 교체 제출 완료 (2027-01-02)**: 이 작품으로 교체 제출 → 하루 1회 재심사 대기.
> 대상: GenRank.com 개발·영상 공모전 2027 **개발 트랙** (참가번호 0993, 김남진) · 마감 2027-01-11(월) 23:59 KST.

## 0. 빠른 확인 — 심사위원용 (2027-01-02 재제출 기준)

**라이브** https://k198km-hue.github.io/4min-110bpm/ · **시연 영상(1:16, 공개)** https://youtu.be/qNUOJW6Z7EA · **이 폴더** `4min-110bpm/` (공개 저장소 `k198km-hue/k198km-hue.github.io` 안)

### 0-1. GenRank.com API를 어디서 어떻게 부르는가
- **베이스 URL**: `https://www.genrank.com/api/v2` — `pipeline/gr_client.py` `BASE = "https://www.genrank.com/api/v2"`, `GenRankClient.get(path)` 가 `requests.Session.get(BASE + path, params=…)` 로 호출. 인증 헤더 `Authorization: Bearer $GENRANK_API_KEY`(키는 환경변수/`~/.config/genrank.env` 에서만 읽고 저장소·화면·영상에 없음).
- **호출하는 엔드포인트 4개** (`pipeline/fetch_genrank.py`, 빌드 타임에 실행 — 방문자 브라우저는 외부 API를 부르지 않음):

| 엔드포인트 | 쓰는 곳 |
|---|---|
| `GET https://www.genrank.com/api/v2/runs?language=ko&weeks=3` | 측정 주 확정 (`status=completed`, `week_start=2026-12-27`) |
| `GET https://www.genrank.com/api/v2/categories?language=ko&limit=1000` | 카테고리 목록 |
| `GET https://www.genrank.com/api/v2/categories/{key}/questions?language=ko&limit=200` | 질문 메타·slug 32개 (8개 카테고리 키) |
| `GET https://www.genrank.com/api/v2/questions/results?language=ko&slugs=<질문 slug 32개>` | AI 6곳 원문 답 168편·엔티티 1,750개 → 감사·장소 선정 |

- **실제 API 응답 발췌(비밀값 없음)**: `data/genrank_api_sample.json` — `sample_request.url = https://www.genrank.com/api/v2/questions/results`, `sample_response_meta.week_start = "2026-12-27"`, `methodology_version = "7.3"`, `generated_at = "2027-01-01T09:30:46.018Z"`, 모델 6곳, `response_text` 원문 일부.
- **감사 결과 원문**: `data/genrank_real_audit.json` (질문 28·답 168·AED 0편·엔티티 1,750) · `data/genrank/questions_index.json`(질문 32개 메타) · `data/genrank_raw/`(응답 캐시 13파일, 로컬).
- **화면의 사용처**: 첫 화면 finding 상자 "AI 답 168편 중 AED 언급 0편"(문구 옆 `GenRank 질문 원문`·`GenRank 엔티티` 링크), `#gap` "145곳/155곳"(GenRank 카테고리 places-travel·places-cultural·질문 링크), 머리말 `GenRank 2026-12-27 주 측정 · 출처 GenRank.com`, 장소 300쪽마다 `GenRank 엔티티 {이름}`·`GenRank 질문` 원문 링크, 질문 28쪽·테마 8쪽·지역 128쪽에도 원문 링크.

### 0-2. 상태 화면 7종 — 주소로 바로 확인 (같은 페이지가 실제로 상태를 바꾼다)
`https://k198km-hue.github.io/4min-110bpm/?state=error` (AED 목록 실패 → 화면 맨 위 "AED 목록을 받지 못했습니다. 지금은 119에 신고가 먼저입니다." + 마지막 성공 자료 2027-01-01 + [다시 받기]) ·
`?state=slow4` ("기기 목록을 불러오는 중입니다.") · `?state=slow8` ("연결이 느립니다. 저장한 목록으로 보여 드립니다.") · `?state=empty` ("이번 주 AI가 추천한 이 지역의 장소가 없습니다.") · `?state=noaded` ("4분(480걸음) 안에 AED가 없습니다. 가장 가까운 기기는 …km — 그때는 119가 먼저입니다." + [119 전화 걸기]) · `?state=done` (0:00 · "4분이 지났습니다. 이제는 119가 먼저입니다." + [119 전화 걸기]) · `?state=denied` ("위치를 켜지 않아도 장소 이름으로 찾을 수 있습니다.").
동작 코드 `site/assets/app.js` `applyState()` — `#state-slot` 맨 앞에 안내를 넣는다(스크롤 없이 첫 화면에 보임). 테스트 `tests/build_logic_test.mjs` 가 7종 문구·동작을 실행 검사한다.

### 0-3. 휴대폰·화면 폭 실측 (2027-01-02 재측정)
| 폭(px) | 320 | 360 | 390 | 430 | 768 | 1440 |
|---|---|---|---|---|---|---|
| 가로 넘침(scrollWidth−clientWidth) | 0 | 0 | 0 | 0 | 0 | 0 |
- 실브라우저 캡처: `docs/screens/` 6장(1920×945) · `demo/_src/mobile/m_home.png`·`m_running.png`·`m_place.png`(390×844, iPhone 크기) · `demo/contact_sheet.jpg`(휴대폰 3대 목업 포함 12컷).
- 360~390px에서 헤더 브랜드가 두 줄로 접히던 문제를 `white-space:nowrap` 로 고쳐 390px 헤더가 한 줄로 보인다(2027-01-02).

### 0-4. 다시 찾아올 이유 — 저장한 장소 (localStorage)
첫 화면·장소 300쪽의 **[저장]** 버튼을 누르면 이 기기의 `localStorage`(`4min110:{장소}`)에만 남고, 첫 화면 **"저장한 장소"** 섹션에 걸음 수와 함께 다시 나타난다(서버 전송 없음). `site/assets/app.js` `renderSaved()`. 실제 동작: 장소 페이지에서 [저장] → 첫 화면에 `국립중앙박물관 — 418걸음`, `독도 — 가장 가까운 AED 154143걸음(4분 초과)` 표시 확인.

### 0-5. 실행 방법 (재현)
```bash
pip install -r requirements.txt     # pillow, requests
export GENRANK_API_KEY=…            # GenRank.com API 키 (저장소에 없음)
export DATA_GO_KR_KEY=…             # data.go.kr 15000652 일반 인증키 (저장소에 없음)
python3 pipeline/fetch_genrank.py && python3 pipeline/audit.py   # GenRank API → 감사(168편 0편)
python3 pipeline/aed_client.py --fetch --rows 500 --sleep 0.3    # 전국 AED 63,718건 (128페이지)
python3 pipeline/places.py --geocode && python3 pipeline/places.py --refine && python3 pipeline/places.py --finalize
python3 pipeline/build.py           # 정적 468쪽 + OG 468장 → site/dist/
python3 tests/check_build.py && python3 tests/check_audit.py
node tests/build_logic_test.mjs && node tests/prototype_logic_test.mjs
python3 -m http.server 8000 --directory site/dist   # http://localhost:8000/ , /?state=error
```

---

## 1. 요약 (3문장)

AI 6곳이 추천한 국내 산·해변·미술관·공원·관광지 300곳 — 그곳에서 누군가 쓰러지면 4분(480걸음) 안에 뛰어갈 자동심장충격기(AED)는 어느 쪽에 있고, 나는 몇 걸음인가.
**실측**: GenRank 2026-12-27 주 측정, 국내 장소 추천 질문 28개에 대한 AI 답 **168편 중 AED·심폐소생술을 말한 답 0편** ('응급'·'심장'·'119'·'병원'도 0편).
첫 화면에서 **[110박자 시작]** 하나를 누르면 손목이 110회/분으로 울리고 화면의 4:00 타이머와 480걸음 게이지가 줄어든다 — 휴대폰이 응급실 포스터이자 메트로놈이 된다.

## 2. 실측 확정 수치 (지어낸 수 0)

### 2-1. GenRank.com — AI 답 168편 중 AED 0편

| 항목 | 값 | 근거 파일 |
|---|---|---|
| 측정 주 | `2026-12-27` (methodology 7.3, `/runs` status completed) | `data/genrank_raw/` |
| 대상 국내 장소 질문 | **32개** (active) | `data/genrank/questions_index.json` |
| 이번 주 측정된 질문 | **28개** (4개는 측정 없음: `korean-surfing-beaches`, `national-parks-for-autumn-leaves`, `national-parks-for-beginner-hikers`, `islands-to-visit-without-a-car`) | `data/genrank_real_audit.json` |
| AI 답변 | **168편** (6개 AI × 28문, 전부 status ok, 평균 1,001자, 최소 76자) | 위 |
| AED 직접 언급 답 | **0편** — `AED｜자동심장충격기｜심장충격기｜제세동기` | 위 `headline` |
| 심폐소생술 언급 답 | **0편** · 심정지·119·응급실 등 **0편** | 위 |
| 넓은 대조군 | '응급' 0 · '심장' 0 · '병원' 0 · '119' 0 · '소방' 0 · '보건' 0 / '안전' 26 · '구조' 5 | 위 `broad_context_responses` |
| 추천 장소 엔티티 | **1,750개** (중복 제거) | 위 `entities` |

### 2-2. 국립중앙의료원 전국 AED — data.go.kr 15000652 `getAedFullDown` 전수 수집

| 항목 | 값 | 근거 |
|---|---|---|
| totalCount | **63,718건** | `data/aed/aed_meta.json` |
| 수집 | **128페이지**(numOfRows 500) 전 페이지 · 페이지 원문 캐시 `data/aed/cache/`(129파일) · 재개 지원 | `pipeline/aed_client.py` |
| 받은 시각 | `2027-01-01T19:35:40+09:00` | `data/aed/aed_snapshot.json` |
| 좌표 유효 | **63,718건 (100.00%)** · 좌표 없음/범위 밖 0 · 중복 일련번호 0 | `aed_meta.json` |
| 24시간 등록 | **35,011건 (54.95%)** = `0000~2400` 34,953 + **`0000~2359` 58**(D2 보정: 둘 다 24시간으로 판정, 원문 표기 병기) | `aed_meta.json` `hours_variants` |
| 그 밖의 운영시간 | 28,691건 (요일별 등록값을 원문 그대로 표시) · 운영시간 정보 없음 **16건** | 위 |
| 응답 필드 | 요일별 `monSttTme~holEndTme`·`sunFrtYon~sunFifYon` 모두 존재(63,718건 전수 확인) | 위 `hours_fields_present: true` |

### 2-3. 장소 300곳 선정 · 좌표 · 걸음 (D2)

| 항목 | 값 | 근거 |
|---|---|---|
| 선정 | 엔티티 1,750개 → 광역 행정명 39개(/r/ 분리)·중복 별칭 합침 29건 정제 → 후보 1,678개 | `data/places.json` |
| 점수 | `2 × 등장 질문 수 + 등장 응답 수` 순, Nominatim(`countrycodes=kr`) 좌표 확인 | `pipeline/places.py` |
| 확정 | **300곳** (후보 646개 훑음 · 좌표 없음/해외 **346개**는 이름·GenRank 링크로 `/aed/none/`에 정직 기록) | `data/places.json` `no_result_entities` |
| 중복 합침(선정 300곳에 적용) | 29건 (예: 설악산 국립공원→설악산, 해운대→부산 해운대해수욕장, 우도(제주)→우도, 대천해수욕장→보령 대천 해수욕장) | `MERGE_MAP` |
| 광역 행정명(/r/ 지역 페이지) | 39개 중 시도 단위 **10개**는 광역 지역 페이지(제주·서울·부산·대구·대전·강원도·전남·고령·김해·익산), 29개는 같은 시군구 지역 페이지로 합침 | `BROAD_ADMIN` |
| 시군구 지역 페이지 `/r/` | **118개** (서울 종로구 22곳, 제주 제주시 …) | `data/places.json` `regions` |
| **4분(480걸음) 안 AED 있음** | **145곳 (48.3%)** · 걸음 범위 3~466걸음 | `stats.in4` |
| **4분 밖(사각지대)** | **155곳 (51.7%)** · 가장 먼 곳 독도 154,143걸음(88.93km), 거제 해금강 6.18km, 계방산 5.37km | `stats` |
| 걸음 중앙값 | 506걸음 | `stats.median_steps` |
| 4분 안 AED 개수 합 | 300곳 반경 4분 안 AED 총 **1,047곳** | 각 장소 `aed_within_4min` |
| 4분 안인데 가장 가까운 AED가 24시간 등록이 아닌 곳 | 90곳 · 운영시간 정보 없음 1곳(내소사) | `stats` |
| 계산 가정 | 우회 보정 ×1.3 · 보폭 0.75m · 120걸음/분 → 4분 = 480걸음 = 360m 보행 = 직선 **276.9m** | `params` |

## 3. 폴더 구성

```
work/4min-110bpm/
  README.md                      이 문서 (D2~D4 반영)
  docs/DESIGN.md · PAGE_STRUCTURE.md · DATA_PIPELINE.md   D1 설계 골격
  demo/                         ★ 2027-01-02 시연 영상 패키지
    4min-110bpm-demo.mp4        최종 영상 (1920×1080·25fps·1:17·H.264+AAC)
    4min-110bpm-demo.srt        한국어 자막(14큐, 영상에 번인한 자막과 동일)
    4min-110bpm-thumb.jpg       YouTube 커스텀 썸네일 1280×720
    contact_sheet.jpg           주요 장면 12컷 검수 시트
    evidence/                   YouTube 게시 증빙 스크린샷 3장
    _src/record.py              라이브 사이트를 Playwright Chromium 으로 실조작·녹화
    _src/build_video.py         내레이션·110bpm 비트·자막·마무리 카드 합성
    _src/make_thumbnail.py · make_contact_sheet.py · narration.json · tts/ · mobile/
    CONTEST_SUBMISSION.md       GenRank 0993 제출 기록(텍스트·URL·시각)
  README.md · LICENSE(MIT) · requirements.txt(pillow·requests) · .gitignore
  .github/workflows/
    deploy.yml                   main 푸시 → site/dist 를 GitHub Pages 로 배포 (actions/deploy-pages)
    weekly.yml                   월요일 00:10 KST(일 15:10 UTC) 주간 자동 갱신: GenRank 수집→감사→AED 전수 재수집→장소 재계산→빌드→검수→커밋
  docs/screens/                  ①~⑥ 실브라우저 라이브 스크린샷 6장 (1920×945, Chrome)
  docs/screens.png               위 6장 2×3 합본 (1956×1578)
  site/
    prototype.html               D1 프로토타입 (동결 — 검사 대상)
    assets/style.css · app.js    빌드가 dist/static/ 으로 복사하는 원본 (110bpm·4:00·480걸음·상태 7종·검색)
    dist/                        ★ D3 빌드 산출물 (468쪽 + 404.html, sitemap.xml, robots.txt, og/*.png 468장, static/, data/)
  pipeline/
    gr_client.py · fetch_genrank.py · audit.py   GenRank 수집·감사 (D1)
    aed_client.py                ★ D2 AED 전수 수집(캐시·재개, 24시간 2359 보정, 통계 리포트)
    places.py                    ★ D2 선정·Nominatim geocode(1차)·refine(2차 limit=8 점수)·최근접 AED → data/places.json
    build.py                     ★ D3 정적 빌더 (HTML·메타·JSON-LD·OG PNG·sitemap)
  tests/
    check_audit.py               D1 수치 재현·키 노출 0·프로토타입 요소 (통과)
    prototype_logic_test.mjs     D1 프로토타입 스크립트 실행 검사 (통과)
    check_build.py               ★ D4 dist 전수 검사 (키 0·깨진 링크 0·중복 title 0·OG 1200×630·메타·수치)
    build_logic_test.mjs         ★ D4 빌드 app.js 실행 검사 (110박자·4:00·480·상태 7종·검색)
    prototype_check.py           D5용 폭별 검사 스크립트 (Playwright 미실행)
  data/
    genrank_real_audit.json      GenRank 감사 원문 (질문 28·답 168·AED 0·엔티티 1,750)
    genrank/2026-12-27/questions_results.json   이번 주 응답 원문
    aed/aed_snapshot.json        ★ AED 63,718건 (좌표·기관·위치·요일별 운영시간·24시간 판정)
    aed/aed_meta.json            ★ 수집 통계 (24시간 비율·변형 표기·결측)
    aed/cache/page_XXXX_500.xml  원문 페이지 캐시 128장 (재개용, 키 없음)
    places_geocode.json          Nominatim 1차 캐시 (후보 195+ …)
    places_geocode2.json         ★ Nominatim 2차 정밀 캐시 (limit=8 결과 536질의, 재개용)
    places.json                  ★ 장소 300·지역 118+39·테마 8·질문 28·통계·계산 파라미터
    places_meta.json             요약 통계 (키 없음)
```

## 4. 실행법 (D1 → D4 전체 재현)

```bash
cd work/4min-110bpm
# D1 (캐시 있으면 API 호출 0)
python3 pipeline/fetch_genrank.py && python3 pipeline/audit.py
# D2 — AED 전수 수집 (페이지 캐시·재개: --max-seconds 로 나눠 돌려도 됨)
python3 pipeline/aed_client.py --check          # DATA_GO_KR_KEY: present|missing (값 출력 안 함)
python3 pipeline/aed_client.py --fetch --rows 500 --sleep 0.3 --max-seconds 250   # 128페이지, 네트워크 빠른 날 약 1~2회
python3 pipeline/aed_client.py --stats          # totalCount·좌표 유효·24시간 비율·결측 리포트
# D2 — 장소 300곳 좌표 (Nominatim 초당 1회, 캐시·재개)
python3 pipeline/places.py --geocode --max-seconds 235   # 1차: 후보 순위대로 limit=1
python3 pipeline/places.py --refine  --max-seconds 240   # 2차: limit=8 + 이름 토큰 커버리지·유형 점수·힌트
python3 pipeline/places.py --finalize                    # 최근접 AED·하버사인·걸음·4분 컷 → data/places.json
python3 pipeline/places.py --report
# D3 — 정적 사이트 빌드
python3 pipeline/build.py                       # → site/dist/ (468쪽 + 404, og 468장, sitemap·robots)
# D4 — 자체 전수 검수
python3 tests/check_audit.py
python3 tests/check_build.py
/workspace/.local/node/bin/node tests/prototype_logic_test.mjs
/workspace/.local/node/bin/node tests/build_logic_test.mjs
# 미리보기: python3 -m http.server 8000 --directory site/dist → http://localhost:8000/ (+ ?state=error 등)
```

## 5. 쓴 외부 API와 실행 (경로 → 코드 → 화면에서 쓰는 곳)

| API 경로 | 코드(file:line) | 화면에서 쓰는 곳 + 링크 |
|---|---|---|
| GenRank `GET /runs?language=ko&weeks=3` | `pipeline/fetch_genrank.py:27` · `gr_client.py:18` | 측정 주 라벨 "2026-12-27 주 측정" → `/about/` |
| GenRank `GET /categories?language=ko&limit=1000` | `pipeline/fetch_genrank.py:31` | 테마 페이지 `/c/{key}/` (← `/ko-kr/c/{category-key}`) |
| GenRank `GET /categories/{key}/questions?limit=200` | `pipeline/fetch_genrank.py:35` | 질문 페이지 `/q/{slug}/` 28쪽·질문 목록 `/q/` |
| GenRank `GET /questions/results?slugs=…` (≤50) | `pipeline/fetch_genrank.py:46` | 장소 카드 "AI 6곳이 답 A편에서 추천" + `/ko-kr/e/{slug}` · `/ko-kr/q/{slug}` · 측정 주 |
| data.go.kr `getAedFullDown?pageNo&numOfRows` (15000652) | `pipeline/aed_client.py:35,233,247` | 장소별 가까운 AED 3곳·운영시간·4분 안 개수 |
| OSM Nominatim `search?q=…&countrycodes=kr&format=jsonv2` | `pipeline/places.py:38,278,552` | 장소 좌표(1차 1건·2차 8건 점수) — 캐시 `data/places_geocode*.json` |
| — (외부 호출 없음) | `pipeline/build.py` | 방문자 브라우저에서 API 호출 0 — 전부 정적 HTML·JSON으로 구움 |

- 숫자가 나오는 모든 화면에 **`/ko-kr/e/{slug}`·`/ko-kr/q/{slug}`·`2026-12-27 주 측정`** 을 붙였다(검사 `tests/check_build.py`).
- 응답 캐시: `data/genrank_raw/` · `data/aed/cache/` · `data/places_geocode*.json`. 실패 시 이전 스냅샷으로 빌드하고 화면에 "마지막 성공 자료 날짜" 표시.

## 6. data.go.kr AED API — D2에서 확정한 것

- 데이터: **국립중앙의료원_전국 자동심장충격기(AED) 정보 조회 서비스** — data.go.kr **15000652**, 무료, 자동승인, XML, 위치·운영시간은 참고용(공식 고지).
- `getAedFullDown` 응답에 요일별 운영시간(`monSttTme..holEndTme`, `sunFrtYon..sunFifYon`)이 **전 건에 존재**함을 63,718건 전수로 확인 → `getEgytAedManageInfoInqire` 보완 불필요.
- 24시간 판정 보정: `0000~2400` 34,953건 + **`0000~2359` 58건** = 35,011건(54.95%). 화면 표기는 "24시간으로 등록(월~일·공휴일 0000~2400)" / "…0000~2359"처럼 등록값 원문을 병기한다.
- 좌표 유효율 100%(63,718/63,718) — 좌표 없음·범위 밖 0건, 중복 일련번호 0건.
- `getAedLcinfoInqire`(반경 조회)는 쓰지 않고 전국 스냅샷에서 하버사인으로 최근접을 계산한다(빌드 타임, 방문자 호출 0).

## 7. 심사에서 확인할 곳 (조건 → 화면 → 파일 → D4 상태)

| 심사 항목 | 확인할 화면 | 근거 파일 | 상태 |
|---|---|---|---|
| 독창성 | 첫 화면 `/` 이 표가 아니라 110박자 메트로놈·480걸음 게이지·대표 장소 답 | `site/dist/index.html`, `site/assets/app.js` | **빌드 완료** |
| 데이터의 새 쓰임 | "AI 답 168편 중 AED 언급 0편" 실측 문장(첫 화면·질문 28·장소 300) | `data/genrank_real_audit.json` | 실측 확정 |
| 사용자와 문제 | 출발 전날 밤 산악회 총무·부모님 나들이 자녀 맥락 + 첫 화면 한 줄 | `docs/DESIGN.md §1~2` | 설계 완료 |
| 핵심 기능 | 110bpm 진동·소리, 4:00/480걸음, 목표 걸음 도착, 4분 경과 119 안내, 장소별 실수치 | `site/dist/p/{300}/`, `app.js` | **동작 검사 통과**(Node DOM 스텁) |
| 디자인과 만듦새 | AED 초록·경고 노랑·붉은 1색, 직접 그린 SVG, 그라데이션·이모지 0, OG 468장 1200×630 | `static/style.css`, `og/*.png` | 검사 통과(실기기 캡처는 D5) |
| 검색 노출 | `/p/` 300 · `/q/` 28 · `/q/` 목록 · `/c/` 8 · `/r/` 128(시군구 118+광역 10) · `/aed/none/` · `/about/` · sitemap 468 · 페이지별 title/desc/canonical/OG/JSON-LD | `site/dist/sitemap.xml` | **중복 title 0·깨진 링크 0** |
| GenRank.com 연결 | 모든 숫자 옆 `/ko-kr/e/{slug}`·`/ko-kr/q/{slug}`·측정 주 `2026-12-27` | `tests/check_build.py` | 누락 0 |
| 안정성 | 상태 화면 7종 실제 동작(`?state=error|slow4|slow8|empty|noaded|done|denied`), 키 노출 0, README API 경로 표 | `app.js`, `tests/build_logic_test.mjs` | 통과 |
| 정직성 | 4분 밖 155곳·좌표를 못 찾은 346개(해외 포함)를 `/aed/none/`에 이름·GenRank 링크로 기록 | `site/dist/aed/none/index.html` | **기록 완료** |

### 페이지 수 (D4 실측)

| 경로 | 수 | 내용 |
|---|---:|---|
| `/` | 1 | 첫 화면: 대표 장소(국립중앙박물관 418걸음) 답 + [110박자 시작] + 가까운 곳 검색(300곳) + 대표 장소 바로가기 + 테마 + 상태 미리보기 |
| `/p/{slug}/` | **300** | 장소별: 걸음·분·가까운 AED 3곳(기관·위치·운영시간·전화)·AI 추천 맥락(질문별 링크)·같은 질문/지역 장소·Place+FAQ JSON-LD |
| `/q/{slug}/` | **28** | 질문별: AI 답 6편 중 AED 0편 + 추천 장소(가까운 AED 순) + FAQ/Collection JSON-LD |
| `/q/` | 1 | 질문 28개 목록 + 측정 없는 질문 4개 |
| `/c/{key}/` | **8** | 산·등산 `mountains` · 해변 `beaches` · 국립공원 `parks` · 미술관·박물관 `museums` · 문화명소 `culture` · 관광명소 `attractions` · 유네스코 `unesco` · 섬 `islands` |
| `/r/{slug}/` | **128** | 시군구 118 + 광역 10 (광역 행정명 39개 중 29개는 같은 시군구 지역 페이지로 합침) |
| `/aed/none/` | 1 | 4분 밖 155곳 · 운영시간 정보 없음 1곳 · 4분 안이지만 24시간 등록 아닌 90곳 · 좌표 못 찾은 346개 |
| `/about/` | 1 | 출처·수집 통계·계산식·선정 기준·한계·라이선스 |
| 합계 | **468 + 404.html** | OG PNG 468장(`og/`), `sitemap.xml` 468 URL, `robots.txt`, `static/`(CSS·JS·places-index.js·favicon) |

## 8. 오류·지연·폴백 문구 (그대로 화면에 띄운다 — `?state=` 로 실제 동작)

| 상태 | 화면 문구 | 이어지는 행동 | 검증 |
|---|---|---|---|
| AED API 오류 | "AED 목록을 받지 못했습니다. **지금은 119에 신고가 먼저입니다.**" + "마지막 성공 자료: 2027-01-01" | [다시 받기] | `?state=error` |
| 4분 안 AED 0곳 | "4분(480걸음) 안에 AED가 없습니다. 가장 가까운 기기는 {km}km — 그때는 119가 먼저입니다." | [119 전화 걸기] · [4분 밖 장소 목록] | `?state=noaded` + 155개 장소 페이지 경고 |
| 위치 권한 거부 | "위치를 켜지 않아도 장소 이름으로 찾을 수 있습니다." | [장소 검색] | `?state=denied` |
| 느림(4초) | "기기 목록을 불러오는 중입니다." | 자동 계속 | `?state=slow4` |
| 느림(8초) | "연결이 느립니다. 저장한 목록으로 보여 드립니다." | 저장 목록 표시 | `?state=slow8` |
| 빈 결과 | "이번 주 AI가 추천한 이 지역의 장소가 없습니다." | [질문 목록으로] | `?state=empty` |
| DeviceMotion 미지원·거부 | "이 기기에서는 걸음을 세지 못합니다. 화면을 두 번씩 탭하세요." | 탭 모드 자동 전환 | `app.js` |
| 4분 경과 | "4분이 지났습니다. 이제는 119가 먼저입니다." | [119 전화 걸기] (`tel:119`) | `?state=done` + 실행 중 0:00 |
| 공통 하단 | "응급 시 119 우선. 이 화면은 설치 위치 참고 정보이며 의학적 조언이 아닙니다." | 모든 화면 고정 | 검사 통과 |

## 9. D4 자체 전수 검수 결과 (실측)

| 검사 | 결과 | 명령 |
|---|---|---|
| D1 감사 수치 재현·키 0 | **OK** — 28문 / 168답 / AED 0 / 엔티티 1750 | `python3 tests/check_audit.py` |
| 프로토타입 로직 | **OK** — 4:00→3:00, 480→475, 박자·진동, 241초 4분 경과 | `node tests/prototype_logic_test.mjs` |
| 빌드 산출물 전수 | **OK** — html 469 · 텍스트파일 478 · 내부링크 10,892개(깨진 링크 0·루트상대 0) · og 468(전부 1200×630·참조 누락 0) · sitemap 468 · 중복 title 0 · 키 노출 0(`grk_`·serviceKey·실제 키 값 스캔) · 그라데이션·이모지 0 · `/p/` 300·`/q/` 28·`/c/` 8·`/r/` 128 | `python3 tests/check_build.py` |
| 빌드 스크립트 로직 | **OK** — 110박자·4:00·480·탭 475·4분 경과·목표 걸음 도착 안내·상태 7종 문구/동작·검색(국립→국립중앙박물관) | `node tests/build_logic_test.mjs` |

### 9-1. D5 라이브 실브라우저 검수 (2027-01-01, Chrome · 뷰포트 1920×945, 라이브 URL 직접 조회)

| 검사 | 결과 | 근거 |
|---|---|---|
| 비로그인 HTTP 응답 | `/` 200 · `/q/` 200 · `/q/{slug}/` 200 · `/p/{slug}/` 200 · `/c/{theme}/` 200 · `/r/{region}/` 200 · `/aed/none/` 200 · `/about/` 200 · `/sitemap.xml` 200(URL 468) · `/robots.txt` 200 · `/static/app.js` · `/og/home.png` 200 | `curl` 실응답 (로그인 없음) |
| 디렉터리 경로 | `/p/`·`/c/`·`/r/` 는 목록 index 페이지를 만들지 않아 404 — 어느 페이지도 이 경로로 링크하지 않음(깨진 링크 0). 테마는 `/c/{key}/`, 지역은 `/r/{slug}/`, 장소는 `/p/{slug}/` 로만 접근 | `tests/check_build.py` 내부링크 10,892개 |
| 첫 화면·110박자 | [110박자 시작] → `3:55`·남은 걸음 `480`·박자 `11` 카운트다운, 화면 탭 1회 → `480→479` (DeviceMotion 없는 데스크톱에서 탭 폴백 자동 표시) | `docs/screens/03-running-110bpm.png` |
| 4분 경과 | `?state=done` → `0:00` · "4분이 지났습니다. 이제는 119가 먼저입니다." · [119 전화 걸기] | `docs/screens/04-done-119.png` |
| 상태 7종 실동작 | `error`·`slow4`·`slow8`·`empty`·`noaded`·`done`·`denied` 모두 해당 문구 표시 확인 | 라이브 페이지 실조회 |
| 검색 | 홈 검색창에 `국립` 입력 → 국립중앙박물관(418걸음)·국립현대미술관 서울(408걸음)·국립경주박물관(116걸음) … 4분 초과 장소는 "(4분 초과)" 병기 | 라이브 실동작 |
| 4분 초과 장소 | `/p/독도/` 154,143걸음·88.93km · `/p/계방산/` 9,308걸음·5.37km — "4분(480걸음) 안에 AED가 없습니다. 가장 가까운 기기는 … — 그때는 119가 먼저입니다." + [119 전화 걸기] | 실응답 HTML |
| 오류 0 | JS 오류·콘솔 오류 0 (110박자 시작·탭 동작 중 `error`/`unhandledrejection`/`console.error` 훅 기록 0건) · 로드 리소스 4건 모두 HTTP 200 (`style.css`·`app.js`·`places-index.js`·`favicon.svg`, `performance` 응답 상태) | 라이브 실측 |
| 스크린샷 6장 | ① 홈 `01-home.png` ② 장소 `/p/국립중앙박물관/` `02-place.png` ③ 110박자 동작 `03-running-110bpm.png` ④ 4분 경과 `04-done-119.png` ⑤ 오류 `?state=error` `05-error.png` ⑥ 사각지대 `/aed/none/` `06-aed-none.png` — 2×3 합본 `docs/screens.png` | `docs/screens/` |

### 9-2. 폭별 실측표 (라이브 페이지, 같은 출처 iframe 으로 폭을 바꿔 `scrollWidth` 실측 — 2027-01-01)

| 뷰포트 폭 | clientWidth | 홈 `/` | 장소 `/p/국립중앙박물관/` | `/aed/none/` | `/q/` | 가로 넘침 |
|---:|---:|---:|---:|---:|---:|---:|
| 320 | 305 | 305 | 305 | 305 | 305 | **0** (요소 넘침 0) |
| 360 | 345 | 345 | 345 | 345 | 345 | **0** |
| 390 (iPhone 14) | 375 | 375 | 375 | 375 | 375 | **0** |
| 430 | 415 | 415 | 415 | 415 | 415 | **0** |
| 768 | 753 | 753 | 753 | 753 | 753 | **0** |
| 1440 | 1425 | 1425 | 1425 | 1425 | 1425 | **0** |

- **D5에서 찾아 고친 결함 1건**: 320·360px 에서 "오류·지연·폴백 화면" 문단의 긴 `<code>?state=error|slow4|…</code>` 가 줄바꿈되지 않아 `scrollWidth` 가 359px 로 넘쳤다(home 320→359, 360→359). `site/assets/style.css` 의 `code` 에 `overflow-wrap:anywhere; word-break:break-word` 를 추가해 재빌드·재배포 후 6폭 전부 넘침 0을 실측 확인했다(수정 커밋 `607f7d5`).
- 문서 세로 길이(참고): 홈 320→2,995 / 360→2,729 / 390→2,610 / 430→2,371 / 768·1440→2,012px · 장소 320→4,367 / 390→3,847 / 1440→2,983px.
- **한계(정직)**: 이 샌드박스에는 휴대폰 실기기와 Playwright Chromium(libnspr4 없음)이 없어, 폭별 실측은 원격 Chrome(Windows)에서 라이브 페이지를 같은 출처 iframe 으로 폭만 바꿔 잰 값이다. 스크린샷 6장은 같은 원격 Chrome 의 1920×945 데스크톱 뷰포트 캡처다. 실제 Android·iPhone 에서의 진동·소리·DeviceMotion 걸음 계측은 아직 실기기로 확인하지 않았다.

## 10. 데이터 출처·한계

- **GenRank.com API v2** — AI 6곳(Claude Haiku 5.5, Gemini 3.5 Flash-Lite, GPT-6 Luna, Google AI Overviews, Naver AI Tab, Naver AI Briefing)의 2026-12-27 주 측정 응답. "출처: GenRank.com" 표기, 왜곡·재판매 금지(약관 §3).
- **국립중앙의료원 전국 자동심장충격기(AED) 정보 조회 서비스** (data.go.kr 15000652) — 위치·운영시간은 **참고용**이며 실제 운영과 다를 수 있음(공식 고지). 이용허락 제한 없음, 무료.
- **OSM Nominatim** — 장소 좌표 지오코딩(초당 1회, User-Agent `4min-110bpm-builder/1.0`, 캐시). © OpenStreetMap contributors, ODbL.
- 계산 가정(README·`/about/`에 명시): 보행 우회 보정 ×1.3, 보폭 0.75m, 120걸음/분 → 4분=480걸음=360m 보행 = 직선 276.9m.
- 한계(화면 `/about/`에도 그대로 적음):
  - 장소 좌표는 Nominatim 검색 결과의 대표점 1개 — 산·공원·섬은 입구·정상 등 한 지점 기준이라 실제 걷는 지점과 차이가 날 수 있다.
  - 이름이 같은 다른 지역 지형을 잘못 고르지 않도록 2차 검증(이름 토큰 커버리지·OSM 유형 점수·국립공원/지역 힌트)을 했고, 그래도 확실치 않은 해외·복합 유산·업소형 이름은 장소 페이지를 만들지 않고 `/aed/none/`에 이름과 GenRank 링크로만 남겼다(346개, 그중 수동 제외 18개 — `FOREIGN_OR_SKIP_SLUGS`).
  - 이번 주 측정 없는 질문 4개는 0편 계산에서 제외("측정 28문"으로 표기). 성별·연령·지역별 GenRank 결과는 쓰지 않는다.
  - 운영시간은 공공데이터에 등록된 값이며 24시간 등록이어도 현장 사정으로 사용하지 못할 수 있다.
- 재현용 중간 파일: `data/aed/cache/`(원문 XML), `data/places_geocode*.json`(Nominatim 원문·질의 기록), `data/places.json`(장소별 AED 3곳·통계).

## 11. 키 관리·안정성

- GenRank 키: 환경변수 `GENRANK_API_KEY` 또는 `~/.config/genrank.env`(600)만. 저장소·HTML·JSON에 `grk_` 0건.
- data.go.kr 키: 환경변수 `DATA_GO_KR_KEY` 또는 `~/.config/aed.env`(600)만. `tests/check_build.py`가 dist 전체에서 패턴과 **실제 키 값**을 스캔해 0건 확인.
- 방문자 브라우저에서 외부 API 호출 0 — 전부 빌드 때 정적 HTML·JSON·PNG로 굽는다(키 노출·한도 위험 0).
- API 한도: GenRank `/questions/results` 는 질문 수만큼 차감, 일요일(KST)은 분 10·일 100으로 하락 → 주간 수집은 월~토. data.go.kr `getAedFullDown` 개발계정 1,000/일 → 128페이지 = 1회 수집으로 충분. Nominatim 초당 1회(2차까지 총 536질의).

## 12. 다음 단계 (D5~D10) 체크리스트

- [x] **D5 (디자인 마감·실측)**: 폭 320·360·390·430·768·1440 라이브 실측(§9-2, 가로 넘침 0) · 스크린샷 6장 `docs/screens/` + `docs/screens.png` 2×3 합본(홈/장소/110박자/4분 경과/오류/사각지대) · `?state=` 7종 실동작 · 검색 `국립`→국립중앙박물관 · JS·콘솔 오류 0 · README §9 표 채움. (Android·iPhone 실기기 진동·소리 확인은 남음)
- [x] **D5 (배포)**: GitHub Pages 공개 배포 완료 — 라이브 https://k198km-hue.github.io/4min-110bpm/ · 비로그인 200 확인 · `.github/workflows/deploy.yml`(main 푸시 → `site/dist` 배포) · `weekly.yml`(월요일 00:10 KST) 작성.
- [x] **D6 (2027-01-02)**: 시연 영상 60~80초 제작·검수 완료 — `demo/4min-110bpm-demo.mp4` (1920×1080·25fps·76.8초) → YouTube 공개 업로드 https://youtu.be/qNUOJW6Z7EA. 빌드 원본(`pipeline/`·`tests/`·`site/assets/`·`data/`)을 공개 저장소 `k198km-hue/k198km-hue.github.io` 의 `4min-110bpm/` 폴더에 함께 공개했다. 별도 저장소 `k198km-hue/4min-110bpm` 는 저장소 생성 권한이 없어 여전히 만들지 못했고, Actions Secrets `GENRANK_API_KEY`·`DATA_GO_KR_KEY` 등록과 weekly 자동 실행 확인은 그 저장소가 생긴 뒤에 한다.
- [x] **D7 (2027-01-02)**: 기존 `0993` 교체 제출 완료 — 작품 이름·배포 URL·커밋 URL·시연 영상 URL·설명은 `demo/CONTEST_SUBMISSION.md` 에 기록. (남진님 지시 `4번제출` + 영상 공개 범위 확인 후 진행)
- [x] **D7-b (2027-01-02 재제출)**: 1차 교체 제출(커밋 `c8b79e6`)은 60.7/80점이었으나 AI 심사위원이 «GenRank.com API 사용» 증거를 못 찾아 예선 통과하지 못함 → 허브 루트 README(작품 전용 안내) · `data/genrank_api_sample.json` · API 전체 URL 코드 명시 · 홈 GenRank 링크 보강 · 저장한 장소(localStorage) 추가 후 같은 날 재제출 → 2027-01-03 00:00 KST 재심사.
- [ ] **D8**: 심사평 읽고 보강 → 재제출. **D10 (1/11)**: 최종.

## 13. 만든 과정·도구·라이선스

- 조사·설계·프로토타입(D1)·수집·빌드·검수(D2~D4): 2027-01-01, AI 어시스턴트(아이비) + 공개 문서·공공 API 실측. 코드는 생성형 AI 도구의 도움을 받아 작성(제출 시 명시).
- 데이터 라이선스: GenRank.com 약관 §3(출처 표기), 공공데이터포털 15000652 이용허락 제한 없음, OSM ODbL. 코드 라이선스: MIT(저장소 공개 시).
- 면책: 응급 시 119 우선. 이 서비스는 설치 위치 참고 정보이며 의학적 조언이 아니다.


## 14. 시연 영상 (2027-01-02) — 76.8초 · 1920×1080

- **YouTube (공개)**: https://youtu.be/qNUOJW6Z7EA — 제목 `4분 110박자 — AI가 추천한 300곳, 가장 가까운 AED까지 몇 걸음일까 | 시연 영상` · 1:17 · 1920×1080 · 25fps · H.264+AAC · 한국어 자막 트랙(14큐) · 커스텀 썸네일 · 카테고리 교육 · 아동용 아님. **쇼츠(세로) 아님.**
- **파일**: `demo/4min-110bpm-demo.mp4` (12.0MB) · `demo/4min-110bpm-demo.srt` · `demo/4min-110bpm-thumb.jpg`(1280×720) · `demo/contact_sheet.jpg`(12컷 검수 시트) · `demo/evidence/`(YouTube 게시 증빙 3장).
- **만든 방법**: 라이브 사이트를 Playwright Chromium(1920×1080)으로 **실제 클릭·입력·휠 스크롤**하며 녹화(`demo/_src/record.py`, 화면 표시 배율 CSS zoom 1.9 = 1010px 폭 반응형 레이아웃 그대로) → 한국어 내레이션 TTS(ko-kr-assistant-5, 8비트, atempo 1.10) + 110bpm(880Hz) 비트음 + 번인 자막 + 마무리 카드 합성(`demo/_src/build_video.py`, 25fps·H.264·AAC 48kHz).
- **장면**: 0:00 훅·첫 화면 → 0:06 국립중앙박물관 418걸음·3분 29초 → 0:11 [110박자 시작] 4:00·480걸음·110bpm → 0:19 4분 경과 0:00·119 → 0:23 GenRank 168편 중 AED 0편 → 0:33 전국 AED 63,718건·145/155곳 → 0:41 검색→장소 페이지(AED 3곳·운영시간·GenRank 링크) → 0:48 `/aed/none/` 독도 154,143걸음 → 0:57 `?state=error` 폴백 → 1:02 마무리 카드(468쪽·OG 468장·320~1440px·LIVE URL·출처).
- **이날 찾아 고친 결함 2건**: ① `?state=error|slow4|slow8|empty|noaded|denied` 안내가 `#state-slot` 맨 끝에 붙어 첫 화면(스크롤 없이)에서는 보이지 않던 문제 → `site/assets/app.js` `applyState()` 가 `#state-slot` 맨 앞에 넣도록 수정(라이브에서 6종 모두 화면 상단 y≈76에 표시 확인). ② 360·390px에서 헤더 브랜드 `4분 110박자` 가 두 줄로 접히던 문제 → `.brand{white-space:nowrap;flex:0 0 auto}`·`.src{min-width:0}` 로 수정(320~1440px 가로 넘침 0 유지, 390px 스크린샷 재확인). 재빌드 후 `check_audit.py`·`check_build.py`·`build_logic_test.mjs`·`prototype_logic_test.mjs` 전부 OK.
- **검수(실측)**: ffprobe 1920×1080·25fps·76.8s·H.264+AAC 48kHz 스테레오 / 라우드니스 **-15.4 LUFS · peak -1.4 dBFS** / 110bpm 비트음 14회(11.6~18.7s) 스펙트럼 확인 / 최종 영상 음성 **faster-whisper(small) 전사**: 8비트 시작 시각 0.0·6.32·11.80·19.36·22.76·42.76·48.70·63.08초가 타임라인(0.30·6.27·11.87·19.40·23.15·42.45·48.74·63.05)과 ±0.4초 안 일치, 자막 14큐와 대본 일치 / 컨택트 시트 12컷 육안 확인(겹침·잘림·오타 0) / 내레이션·자막 수치는 §2 실측값만 사용(168편 0편, 63,718건, 300곳 145/155, 418걸음 3분 29초, 독도 154,143걸음 88.93km, 468쪽·OG 468장).
- **정직 고지**: 영상의 조작(클릭·탭·검색·스크롤)은 실제 라이브 사이트에서 일어난 것이고, 4분 경과 화면은 4분을 기다리는 대신 사이트가 제공하는 상태 화면 `?state=done` 으로 보여 주었다. 내레이션은 AI 음성(TTS)이며 화면·코드도 AI 어시스턴트로 작성했다.

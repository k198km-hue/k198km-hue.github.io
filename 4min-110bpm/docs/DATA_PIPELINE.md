# 데이터 파이프라인 설계 (D1 골격 → D2 구현)

> 모든 계산은 빌드 때 API 응답·공식 좌표만으로 한다. 지어낸 수 0. 키는 빌드 환경변수에만 있고 산출물(JSON·HTML)에 남지 않는다.

## 0. 소스

| 소스 | 경로/문서 | 상태 (2027-01-01) |
|---|---|---|
| GenRank API v2 | `https://www.genrank.com/api/v2` — `/runs`, `/categories`, `/categories/{key}/questions`, `/questions/results?slugs=` | **실측 완료** (키: `~/.config/genrank.env`, D1 마감 시 잔여 926/1,000) |
| 국립중앙의료원 전국 AED | `https://apis.data.go.kr/B552657/AEDInfoInqireService/getAedFullDown` 외 2개 | **명세 확정, 키 없음(승인 대기)** — `data/aed/aed_api_spec.json` |
| OSM Nominatim (장소 좌표) | `https://nominatim.openstreetmap.org/search?q=…&format=json` | 200 확인(이전 조사), 1 req/s 예절 |

## 1. GenRank 수집 (D1 완료)

1. `GET /runs?language=ko&weeks=3` → 현재 주 `week_start=2026-12-27`, `status=completed`, methodology `7.3`.
2. `GET /categories?language=ko&limit=1000` → 657개 중 국내 장소 추천 카테고리:
   `places-travel`(하위 포함 38문), `places-cultural`(5문) → 해변·산·국립공원·관광명소·유네스코·섬·미술관·박물관.
3. `GET /categories/{key}/questions?limit=200` 로 질문 slug·원문·status 확인 → 국내 질문 **32개**(active) 선정, 해외/국가 질문 제외.
   - 카테고리 657개 확인 결과 **도시 공원 단독 카테고리는 없고 '국립공원'(`places-travel-parks`)만** 있음 → '공원' 테마는 국립공원으로 매핑. 미술관은 `places-cultural`의 `cultural-best-general-9`("요즘 가볼 만한 미술관 추천해 줘"), 박물관은 `cultural-best-general-8`.
4. `GET /questions/results?slugs=…` (≤50개) → 질문별 `responses[6]`(response_text·model_id·status) + `entities[]`.
   - **한도 주의**: 반환 질문 수만큼 일·월 한도 차감(32문 = 32건). 일요일(KST)은 기본 한도(분 10·일 100)로 내려감 → 주간 수집은 월~토에.
   - 응답은 `data/genrank_raw/<sha1>.json` 에 캐시, 주별 통합본은 `data/genrank/{week}/questions_results.json`.
5. **audit** (`pipeline/audit.py`) → `data/genrank_real_audit.json`.
   - 현재 결과: 질문 32 중 측정 28(6 AI×28=**168편**), 미측정 4, 장소 엔티티 **1,750개**.
   - AED 직접 언급 0편 · 심폐소생술 0편 · 심정지/119/응급실 등 0편. 대조군: '안전' 26편, '구조' 5편, '응급'·'심장'·'병원'·'119' 각 0편.
   - 모델별 응답 수: 6개 AI 각 28편 (Claude Haiku 5.5, Gemini 3.5 Flash-Lite, GPT-6 Luna, Google AI Overviews, Naver AI Tab, Naver AI Briefing).

## 2. 장소 목록 (D2)

- 입력: `data/genrank/{week}/questions_results.json` 의 질문별 `entities[]`(id·slug·name) + 각 응답의 `entities`(role=answer).
- 점수: `place_score = 등장한 질문 수(다른 질문에서 반복 추천될수록↑) × 가중치 + 등장 응답 수`.
- 상위 300~400곳 선별. 제외: 이름이 지역명(예: "제주", "경주")이거나 좌표를 못 찾은 곳(제외 개수를 README에 표기).
- 장소 페이지 id: `slug`(API의 엔티티 slug 그대로) → URL `/p/{urlencoded slug}/`.

## 3. 장소 좌표 (D2)

- Nominatim `search?q={장소명} 대한민국&format=json&limit=1&accept-language=ko` → lat/lon. **초당 1회 이하**, UA에 연락처 표기.
- 좌표 검증: 대한민국 범위(lat 33~39, lon 124~132), 이전 프로젝트(`genrank-korea-route/data/geocode.json`)의 검증 좌표가 있으면 재사용.
- 좌표를 못 찾은 장소는 페이지를 만들지 않고 개수만 정직하게 적는다.

## 4. AED 데이터 (D2 — 키 확보 후)

1. `getAedFullDown?serviceKey=…&pageNo={n}&numOfRows={rows}` 페이지 루프로 전국 데이터 수집:
   - 첫 호출 `numOfRows=1` 로 `totalCount` 확인 → `numOfRows`(최대값은 응답으로 확인) 로 페이지 수 계산.
   - 응답 XML `<item>` 파싱: `serialSeq`, `org`, `buildPlace`, `buildAddress`, `sido`, `gugun`, `wgs84Lon`, `wgs84Lat`, `managerTel`, `clerkTel`, `model`, `mfg`, 요일별 `*SttTme/*EndTme`, `sunFrtYon..sunFifYon`.
   - **확인 필요**: 현재 상세기능 표에는 `getAedFullDown` 에 운영시간 필드가 없고 2016 가이드에는 있음 → 키 확보 후 실제 응답 확인. 없으면 `getEgytAedManageInfoInqire`(시도/시군구별, 운영시간 포함)로 보완.
2. 정제: `wgs84Lat`/`wgs84Lon` 이 비었거나 0이거나 범위 밖이면 제외(제외 수 기록). `serialSeq` 중복 제거.
3. 저장: `data/aed/aed_snapshot.json` (좌표·기관·위치·운영시간·출처) + `data/aed/aed_meta.json`(받은 시각, totalCount, 유효 건수, 제외 건수).

## 5. 최근접 AED 와 걸음 계산 (D2)

- 거리: 하버사인 직선거리 `d_m`.
- 보행거리 추정: `walk_m = d_m × 1.3` (도로 우회 보정 1.3 — 가정임을 README에 명시).
- 걸음 수: `steps = round(walk_m / 0.75)` (보폭 0.75m).
- 예상 분: `minutes = steps / 120` (120걸음/분).
- **4분 컷**: `steps ≤ 480` ⇔ `walk_m ≤ 360m` ⇔ `d_m ≤ 277m`.
- 각 장소마다 `d_m` 오름차순 상위 3곳 저장. 4분 안 0곳이면 가장 가까운 1곳과 km 표기.
- 운영시간 판정: 요일별 `*SttTme=0000` & `*EndTme=2400` 이면 "24시간으로 등록" 이라 표기(참고용 데이터임을 병기). 아니면 원문 시각 그대로 표시 + "운영시간 참고용".

## 6. 빌드 (D3)

`python build.py` — 키가 없어도 저장 스냅샷(`data/genrank/{week}/`, `data/aed/aed_snapshot.json`)만으로 빌드.
- pages: `/`, `/p/{slug}/`, `/q/{slug}/`, `/c/{key}/`, `/r/{leaf}/`, `/aed/none/`, `/about/`.
- 페이지별 title·description·og:image·JSON-LD·canonical 생성 → `dist/`.
- `sitemap.xml`·`robots.txt`.
- 키 스캔 테스트(`tests/check_audit.py`): `grk_`·`serviceKey=` 문자열이 산출물에 0건인지 확인.

## 7. 주별 갱신 (D6 이후)

- GitHub Actions `weekly.yml`: 일요일 01:00 KST(일요일 한도 주의 → 월요일 00:10 KST 권장)에
  `/runs` 확인 → 새 주 완료 시 `/questions/results` 32문 수집 → audit → AED 스냅샷 갱신 → build → Pages 배포.
- Actions Secrets: `GENRANK_API_KEY`, `DATA_GO_KR_KEY`. 로컬은 `~/.config/genrank.env`, `~/.config/aed.env`(chmod 600).

## 8. 이번 D1에서 확정한 것 / 남은 것

- 확정: 질문 32개 목록·응답 168편 실측·AED 0편 문장·엔티티 1,750개·AED API 명세 3개 오퍼레이션·한도 상태(D1 마감 시 GenRank 잔여 926/1,000, 월 9,926/10,000).
- 남음: data.go.kr 키(남진님 승인·인증) → AED 전국 수집 → 장소 좌표 300곳 → 빌드.

## 9. D2~D4 실행 결과 (2027-01-01 실측)

- **AED 전수 수집**: `getAedFullDown` 128페이지(numOfRows 500) → `totalCount` 63,718 = 좌표 유효 63,718(100%) · 좌표 없음/중복 0. 24시간 등록 35,011(54.95%) = `0000~2400` 34,953 + `0000~2359` 58(변형 표기도 24시간으로 보정, 원문 표기 병기). 그 밖의 운영시간 28,691 · 운영시간 정보 없음 16. 페이지 원문 캐시 `data/aed/cache/`(129파일)로 재개 지원.
- **장소 선정**: 엔티티 1,750 → 광역 행정명 39개(/r/) · 중복 별칭 29건 합침 → 후보 1,678개. 점수순으로 Nominatim `countrycodes=kr` 1차(limit=1) → 문제 후보는 2차 refine(limit=8, 이름 토큰 커버리지 ≥ 1.0 · OSM 유형 점수 ≥ 0 · 국립공원/지역 힌트 · `0000`…). 최종 **300곳**, 좌표 없음/해외 346개는 `/aed/none/`에 기록.
- **걸음 결과**: 4분(480걸음=직선 276.9m) 안 AED 있음 **145곳(48.3%)**, 4분 밖 **155곳(51.7%)** — 최대 독도 154,143걸음(88.93km). 걸음 중앙값 506. 4분 안인데 가장 가까운 AED가 24시간 등록이 아닌 곳 90곳, 운영시간 정보 없음 1곳.
- **빌드**: `/p/` 300 · `/q/` 28 + 목록 1 · `/c/` 8 · `/r/` 128(시군구 118 + 광역 10) · `/aed/none/` · `/about/` · `/` = **468쪽** + 404.html, OG PNG 468장(1200×630), `sitemap.xml` 468 URL.
- **검수**: `tests/check_audit.py` · `tests/check_build.py` · `tests/prototype_logic_test.mjs` · `tests/build_logic_test.mjs` 모두 통과 — 키 노출 0, 깨진 내부 링크 0(10,892개 검사), 중복 title 0, 그라데이션·이모지 0, 상태 7종 동작.

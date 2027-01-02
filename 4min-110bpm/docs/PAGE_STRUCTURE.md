# 정적 페이지 구조 · 메타/OG/entity 링크 규격 (D1 골격)

> 목표: 300~400쪽 정적 생성(GitHub Pages + Actions 빌드). 모든 페이지는 **첫 HTML에 본문이 있고**, 주소마다 `title`·`description`·`og:image` 가 다르며, **숫자 옆에 GenRank 상세 주소와 측정 주**가 붙는다.

## 1. URL 트리

| 경로 | 수(목표) | 내용 | title 예시 |
|---|---:|---|---|
| `/` | 1 | 첫 화면(대표 장소 1곳의 답 + [110박자 시작]) | `4분 110박자 — AI가 추천한 곳, 가장 가까운 자동심장충격기까지` |
| `/p/{place-id}/` | 300+ | 장소별 결과(걸음·AED 카드·AI 추천 맥락) | `북한산 하늘길, AED 320걸음 — 4분 110박자` |
| `/q/{slug}/` | 28~32 | 질문별: AI 답 N편 중 AED 0편 + 추천 장소 목록(걸음 순) | `초보자에게 가장 좋은 등산 코스는? — AI 답 6편 중 AED 0편 \| 4분 110박자` |
| `/c/{key}/` | 8 | 테마별(산·등산, 해변, 국립공원, 미술관·박물관, 문화명소, 관광명소, 유네스코, 섬) | `산·등산 — AI가 추천한 5개 질문·N곳의 AED 걸음 거리 \| 4분 110박자` |
| `/r/{leaf}/` | 20~30 | 지역(시·군·구)별: 그 지역 추천 장소의 4분 안 AED 비율 | `서울 종로구 — AI 추천 장소 N곳 중 4분 안 AED O곳 \| 4분 110박자` |
| `/aed/none/` | 1~3 | "4분 안에 AED가 없는 AI 추천 장소" 모음 | `AI 추천 장소 N곳, 4분 안에 AED가 없다 — 4분 110박자` |
| `/about/` | 1 | 데이터·계산식·출처·한계·면책 | `출처와 계산 방법 — 4분 110박자` |

- `sitemap.xml`(전체), `robots.txt`(Allow all, sitemap 지정), `canonical` 각 페이지 자기 주소.
- 주소는 영문 slug/ASCII + 필요 시 퍼센트 인코딩. 예: `/p/북한산-하늘길/` → 디렉터리명은 URL-encoded, canonical도 같은 형태.

## 2. 페이지별 메타 템플릿

### 장소 `/p/{id}/`
- `title`: `{장소명}, AED {N}걸음 — 4분 110박자` (4분 밖이면 `{장소명}, 가장 가까운 AED {N}걸음({km}km) — 4분 110박자`, 없으면 `{장소명}, 4분 안에 AED 없음 — 4분 110박자`)
- `description`: `AI {K}곳이 추천한 {장소명}에서 가장 가까운 자동심장충격기({설치기관명}, {운영시간 요약})까지 {N}걸음. 이 장소를 권한 답 {A}편 중 AED를 말한 답 0편. {week} 주 측정.`
- `og:image`: `/og/p/{place-id}.png` — 장소명·걸음 수·기관명·"4분 110박자"를 그린 1200×630 PNG(SVG→PNG 빌드). placeholder 금지.
- JSON-LD: `Place`(name, address) + `FAQPage` 1개(질문: "이 장소에서 가장 가까운 AED는?" 답: 위 문장).

### 질문 `/q/{slug}/`
- `title`: `{질문 원문} — AI 답 {A}편 중 AED 0편 | 4분 110박자`
- `description`: `GenRank {week} 주 측정: 이 질문에 AI 6곳이 답한 {A}편 중 AED·심폐소생술을 말한 답 0편. 추천 장소 {P}곳 중 4분(480걸음) 안에 AED가 있는 곳 {X}곳.`
- `og:image`: `/og/q/{slug}.png`

### 테마 `/c/{key}/` · 지역 `/r/{leaf}/`
- 각각 `{테마명} — AI 추천 장소 {P}곳의 AED 걸음 거리`, `{지역명} — AI 추천 장소 {P}곳 중 4분 안 AED {X}곳`.

## 3. 숫자 옆 출처 링크 규칙 (entity 링크 누락 0)

| 숫자 | 바로 옆에 붙이는 링크 | 예 |
|---|---|---|
| 장소 이름·추천 AI 수·답 편수 | `https://www.genrank.com/ko-kr/e/{entity-slug}` | `AI 6곳이 추천한 [북한산 하늘길](https://www.genrank.com/ko-kr/e/북한산-하늘길)` |
| 질문 | `https://www.genrank.com/ko-kr/q/{question-slug}` | `[답 24편](https://www.genrank.com/ko-kr/q/mountain-trails-beginners-ko)` |
| 카테고리 | `https://www.genrank.com/ko-kr/c/{category-key}` | `[산 및 등산로](https://www.genrank.com/ko-kr/c/places-travel-mountains)` |
| 측정 주 | 텍스트 라벨 + `/about/` 링크 | `2026-12-27 주 측정 · 출처 GenRank.com` |

- entity slug 는 API 응답의 `entities[].slug` 를 그대로 쓴다(값을 지어내지 않음). 링크는 항상 `rel="noopener"` 없이 일반 `<a href>`(정적 HTML).
- 페이지 하단 고정: "출처: GenRank.com (AI가 답한 횟수·순위 사실이며 품질 평가·추천·보증이 아닙니다)."

## 4. 빌드 산출물 (D3)

- `dist/` — 페이지 HTML, `sitemap.xml`, `robots.txt`, `og/*.png`, `static/`(CSS·JS·SVG), `data/*.json`(주별 스냅샷, **키 없음**).
- `docs/screens.png` — 390×844 6장(첫 화면/장소 결과/110박자/4분 경과/빈 결과/오류).
- `tests/phone_report.py` — 폭 320·360·390·430·768·1440 실측(넘침 0, 터치 44px↑, 대비 4.5:1↑) → README 표.

## 5. 주별 갱신

- `GET /api/v2/runs?language=ko` → 최신 `status: completed` 인 `week_start` 확인(현재 2026-12-27).
- 새 주가 확정되면 `weekly.yml` Actions가 GenRank 수집 → audit → build → Pages 배포.
- AED 데이터는 같은 빌드에서 `getAedFullDown` 을 다시 받아 스냅샷 교체(마지막 성공 날짜 기록). 실패 시 이전 스냅샷으로 빌드하고 화면에 "마지막 성공 자료 날짜" 표시.

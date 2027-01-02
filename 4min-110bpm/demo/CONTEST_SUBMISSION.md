# GenRank 개발 트랙 0993 교체 제출 기록 — 「4분 110박자」 (2027-01-02)

## 제출 결과

- **참가 번호**: 0993 (김남진, 개발 트랙)
- **작품 이름**: `4분 110박자 — AI가 추천한 300곳, 가장 가까운 AED까지 몇 걸음인가` (44자 — 폼 제한 80자)
- **낸 시각**: 2027-01-02 **11:15 KST** (GenRank 표기 `2027. 1. 2. 오전 11:15`)
- **상태 문구**: 「개발 트랙 예선 기다리는 중」 · 「예선 심사를 하고 있습니다. 보통 5분 안에 끝납니다. 그동안 목록에는 앞서 통과한 작품이 보입니다.」 · 「제출했습니다. 마감 전까지 다시 제출할 수 있습니다.」
- **공개 작품 페이지**: https://www.genrank.com/ko-kr/contest/works/dev/0993 (재심사 완료 후 새 작품·점수로 갱신됨)
- **제출 확인 화면**: https://www.genrank.com/ko-kr/contest/submit/dev

## 제출한 값

| 항목 | 값 |
|---|---|
| 작품 이름 | 4분 110박자 — AI가 추천한 300곳, 가장 가까운 AED까지 몇 걸음인가 |
| GitHub 커밋 주소 (심사 대상) | https://github.com/k198km-hue/k198km-hue.github.io/commit/c8b79e601d618c83fa3ce979d4c93b34297fa640 |
| 배포 주소 | https://k198km-hue.github.io/4min-110bpm/ |
| 시연 영상 주소 | https://www.youtube.com/watch?v=qNUOJW6Z7EA (= https://youtu.be/qNUOJW6Z7EA) |
| 소셜 게시물 주소 | (비움) |
| 설명 | 1,962 / 2,000자 (`submission/description.txt`) |
| 쓴 AI 도구와 남의 자료 | 403 / 500자 (`submission/ai_tools.txt`) |
| 권리 동의 | 체크 |

### 설명 전문 (`submission/description.txt`)

```
「4분 110박자」 — AI 6곳이 추천한 국내 장소 300곳, 그곳에서 누군가 쓰러지면 4분(480걸음) 안에 뛰어갈 자동심장충격기(AED)는 어디에 있고 나는 몇 걸음인지 보여 주는 무료 정적 웹앱입니다. https://k198km-hue.github.io/4min-110bpm/

■ 왜 이 서비스인가
GenRank 2026-12-27 주 측정, 국내 장소 추천 질문 28개에 대한 AI 답 168편 중 AED·자동심장충격기·심폐소생술을 말한 답은 0편이었습니다('응급'·'심장'·'119'·'병원'도 0편). AI는 어디를 가라고는 말하면서, 그곳에서 쓰러졌을 때 가장 가까운 제세동기가 어디인지는 말하지 않았습니다. 출발 전날 밤 산악회 총무와 부모님을 모시는 자녀가 'AED가 몇 걸음인지'를 3초 안에 확인하도록 만들었습니다.

■ 독창성
순위·지도·대시보드가 아니라 첫 화면이 메트로놈입니다. [110박자 시작]을 누르면 4:00 타이머와 480걸음 게이지가 함께 줄고 110회/분 가슴압박 리듬이 울립니다(휴대폰 진동·소리, 데스크톱은 화면 탭=1걸음). 4분이 지나면 0:00과 함께 "4분이 지났습니다. 이제는 119가 먼저입니다."와 [119 전화 걸기]가 남습니다.

■ 데이터의 새 쓰임 (GenRank API + 공공데이터)
GenRank API v2로 질문 28개·AI 답 168편을 받아 전수 낱말 감사 → 추천 장소 엔티티 1,750개 → 300곳 선정. 국립중앙의료원 전국 자동심장충격기 정보(data.go.kr 15000652) 128페이지 63,718건을 전수 수집해 300곳의 하버사인 최근접 AED를 계산했습니다. 결과: 4분(480걸음) 안 145곳(48.3%) · 밖 155곳(51.7%). 가장 먼 독도는 154,143걸음·88.93km. 숫자가 나오는 모든 화면에 "GenRank 2026-12-27 주 측정"과 /ko-kr/q/{질문}·/ko-kr/e/{엔티티} 원문 링크를 붙였고, 계산 가정(우회 보정 ×1.3·보폭 0.75m·120걸음/분)도 화면에 적었습니다.

■ 실사용 완성도·검색
정적 페이지 468쪽(장소 300·질문 28·테마 8·지역 128·/aed/none/·/about/), 페이지마다 title·description·canonical·OG 1200×630·JSON-LD. 빌드 때 전부 HTML로 구워 방문자 브라우저의 외부 API 호출은 0입니다. 검색창에 '국립'을 넣으면 국립중앙박물관 418걸음·국립현대미술관 서울 408걸음 등이 즉시 뜨고, 장소 페이지에는 가까운 AED 3곳(기관·위치·요일별 운영시간·전화·모델·일련번호)이 나옵니다. 24시간 등록은 35,011건(54.95%)뿐이라는 사실도 함께 표시합니다.

■ 안정성·정직
?state=error|slow4|slow8|empty|noaded|denied|done 7종 상태 화면이 실제로 동작합니다. 오류 화면은 첫 화면 맨 위에 "AED 목록을 받지 못했습니다. 지금은 119에 신고가 먼저입니다."와 마지막 성공 자료(2027-01-01)를 띄웁니다. 4분 밖 155곳과 좌표를 못 찾은 346개(해외 포함)는 /aed/none/에 이름·GenRank 링크로 숨김없이 기록했습니다. GenRank API 키·공공데이터 키는 저장소·화면에 0건(검사 스크립트로 전수 스캔), 방문자 외부 호출 0. README에 실행법·API 경로·한계를 적었고 빌드 원본(pipeline·tests·data)도 같은 공개 저장소에 있습니다.

■ 출처
출처: GenRank.com (2026-12-27 주 측정 · AI가 답한 횟수 사실이며 품질 평가·보증이 아닙니다). AED: 국립중앙의료원 전국 자동심장충격기 정보(data.go.kr 15000652), 참고용이며 실제 운영과 다를 수 있습니다. 좌표 © OpenStreetMap contributors (Nominatim, ODbL). 응급 시 119 우선, 이 화면은 설치 위치 참고 정보이며 의학적 조언이 아닙니다.
```

### 쓴 AI 도구와 남의 자료 전문 (`submission/ai_tools.txt`)

```
· 화면·코드·문서·내레이션 대본: AI 어시스턴트(아이비·Claude 기반)로 작성하고 실데이터로 검증, 사람(김남진)이 주제·검수·제출.
· 시연 영상: 라이브 사이트를 Playwright Chromium으로 실제 조작·녹화, 합성은 Python(Pillow·ffmpeg). 내레이션은 AI 음성(TTS, ko-kr-assistant-5), 한국어 자막 별도.
· 데이터: GenRank.com API v2(2026-12-27 주 측정, 방법론 7.3), 국립중앙의료원 전국 자동심장충격기 정보(data.go.kr 15000652), © OpenStreetMap contributors (Nominatim, ODbL).
· 코드 라이선스 MIT. 남의 음악·그림·영상 소재 없음. 다른 공모전 수상작·의뢰·협찬 없음.
```

## YouTube 공개 업로드

- **URL**: https://youtu.be/qNUOJW6Z7EA (영상 ID `qNUOJW6Z7EA`)
- **제목**: `4분 110박자 — AI가 추천한 300곳, 가장 가까운 AED까지 몇 걸음일까 | 시연 영상` (52자)
- **공개 상태**: 공개(Public) · 게시 날짜 2027-01-02 · 길이 1:17 · 1920×1080 · 25fps
- **자막**: 한국어 자막 트랙 게시(14큐, `4min-110bpm-demo.srt`) · 영상에 같은 자막 번인
- **썸네일**: `4min-110bpm-thumb.jpg` (1280×720) 적용
- **카테고리**: 교육 · 아동용 아님 · 구독자 알림 해제 · 설명 1,382자(타임스탬프 6개, 각 10초 이상 간격)
- **다른 영상**: Readwith 일부 공개(`-bUAr7BKD6M`)·Ten Flavors(`EjiPoxwje8E`)·기존 공개 영상 무수정 (Studio 목록 스크린샷으로 확인)
- 파일: `4min-110bpm-demo.mp4` (1920×1080 · 25fps · 76.8초 · H.264+AAC 48kHz · 12.0MB · -15.4 LUFS)

## 커밋 이력 (k198km-hue/k198km-hue.github.io, main)

| 커밋 | 내용 |
|---|---|
| `834ef30` | 빌드 원본 공개(pipeline·tests·site/assets·data·docs·requirements) + `?state=` 안내를 `#state-slot` 맨 위에 표시하도록 수정 |
| `61157e4` | 320~430px 좁은 화면에서 헤더 브랜드 한 줄 유지(`white-space:nowrap`) |
| **`c8b79e6`** | **시연 영상 76.8초·YouTube 공개·demo 소스·README 갱신 ← GenRank에 제출한 커밋(심사 대상)** |

- 라이브 배포: 세 커밋 모두 `pages build and deployment` success → https://k198km-hue.github.io/4min-110bpm/ 200
- 제출 커밋 페이지(비로그인 200): https://github.com/k198km-hue/k198km-hue.github.io/commit/c8b79e601d618c83fa3ce979d4c93b34297fa640
- 공개 저장소의 `4min-110bpm/` 폴더에 배포본 468쪽과 함께 `README.md`·`pipeline/`·`tests/`·`site/assets/`·`data/`(감사·장소·지오코딩 캐시)·`docs/`·`demo/` 가 들어 있다.

## 증빙 파일

| 파일 | 내용 |
|---|---|
| `downloads/genrank-0993-4min-110bpm-submitted-2027-01-02.png` | 제출 완료 화면(작품 이름·커밋·영상·낸 시각 11:15·"예선 심사를 하고 있습니다") |
| `demo/evidence/04-genrank-0993-submitted-top.png` | 같은 화면 사본 |
| `demo/evidence/05-genrank-0993-form-bottom.png` | 제출 폼 하단(설명 1,962/2,000자·AI 도구 403자) |
| `demo/evidence/01-yt-studio-list-public.png` | YouTube Studio 콘텐츠 목록(공개·2027. 1. 2. 게시일·1:17) |
| `demo/evidence/02-yt-published-dialog.png` | 게시된 동영상 대화상자(링크 youtu.be/qNUOJW6Z7EA) |
| `demo/evidence/03-yt-watch-public.png` | 공개 재생 페이지(제목·설명·번인 자막) |
| `demo/contact_sheet.jpg` | 최종 영상 주요 장면 12컷 검수 시트 |
| `demo/4min-110bpm-demo.mp4` · `.srt` · `4min-110bpm-thumb.jpg` | 최종 영상·자막·썸네일 |

## 검증(제출 직후)

- `youtube.com/oembed?url=https://youtu.be/qNUOJW6Z7EA` → 200, 제목 `4분 110박자 — AI가 추천한 300곳, 가장 가까운 AED까지 몇 걸음일까 | 시연 영상`, 작성자 `김남진`
- `https://www.youtube.com/watch?v=qNUOJW6Z7EA` → 200 (공개)
- `https://k198km-hue.github.io/4min-110bpm/` · `/README.md` · `/pipeline/build.py` · `/pipeline/fetch_genrank.py` · `/data/genrank_real_audit.json` · `/demo/README.md` → 모두 200
- 커밋 페이지 → 200
- 다음 재심사 확인: 제출 후 약 5분 내 예선 심사 완료 → `https://www.genrank.com/ko-kr/contest/works/dev/0993` 공개 페이지에서 새 점수·심사평 확인

---

# 재제출 (2027-01-02 11:26 KST) — 1차 결과 60.7/80 · 예선 통과하지 못함 → 증빙 보강 후 재제출

## 1차 교체 제출(11:15) 심사 결과 — 바로 회신됨

- **점수**: AI 심사위원 1차 점수 **60.7 / 80** (이전 「Ten Flavors」 51.9 → +8.8). 심사위원별: Claude 62.0 · GPT 54.0 · Gemini 55.0 · JEV 65.0 · Drex 60.0 · Liquid 68.0.
- **결과**: **「개발 트랙 예선 통과하지 못함」** — 탈락 사유는 **「GenRank.com API를 씀」 증빙 미확인** 하나.
  - 심사평: GPT "수집 코드가 보이지만 GenRank.com 주소로 요청하는 부분은 확인되지 않습니다." · Gemini/Drex/Liquid "코드에서 GenRank.com API 호출을 찾지 못했습니다."
  - 안정성 0/3 사유: "확인된 README는 저장소 허브 안내이며 이 작업의 실행 방법과 사용 API 경로를 설명하지 않습니다." → **AI 심사위원이 허브 저장소 루트의 README.md(허브 안내문)를 이 작품 README로 읽음.**
- 항목별: 독창성 9.2 · 데이터의 새 쓰임 8.3 · 사용자와 문제 5.0 · 핵심 기능 9.2 · 디자인과 만듦새 5.8 · 검색 노출 9.5 · GenRank.com 연결 7.2 · 안정성 6.5.
- 감점 요인: API 호출 코드·응답 증거가 보이지 않음(치명) · 재방문 이유(저장 목록·알림) 미노출 · 휴대폰 완성도 자료 부족 · 홈 화면 GenRank 링크가 질문 1곳뿐.
- GenRank 안내: "새로 낸 작품은 예선을 통과하지 못했고… 마감 전에 고쳐서 다시 내 주세요. 오늘 추가 심사를 이미 해서 지금 내면 내일 0시(한국 시간)부터 심사합니다."

## 2차 제출 전에 고친 것 (커밋 `6c984b0`)

| 고친 것 | 내용 |
|---|---|
| 허브 루트 `README.md` | 맨 위에 4min-110bpm 전용 섹션 — 라이브 URL·시연 영상·**호출하는 `https://www.genrank.com/api/v2` 엔드포인트 4개 전체 주소**·코드 위치(`4min-110bpm/pipeline/gr_client.py`·`fetch_genrank.py`)·실제 응답 샘플 경로·상태 화면 7종·320~1440px 실측·실행법 (기존 허브 서비스 링크는 아래에 유지) |
| `4min-110bpm/README.md` | 「0. 빠른 확인 — 심사위원용」 섹션 추가(API 엔드포인트·코드·샘플 응답·상태 7종 주소·폭 실측·저장한 장소·실행법) |
| `4min-110bpm/data/genrank_api_sample.json` | 실제 GenRank API 응답 발췌 — `sample_request.url = https://www.genrank.com/api/v2/questions/results`, `week_start 2026-12-27`, `methodology_version 7.3`, `generated_at 2027-01-01T09:30:46.018Z`, 모델 6곳, `response_text` 원문 |
| `4min-110bpm/pipeline/gr_client.py`·`fetch_genrank.py` | 전체 엔드포인트 URL을 docstring·호출 줄 주석에 명시(코드 `BASE + path`, `requests.Session.get`) |
| 홈 화면 GenRank 링크 | finding 상자에 `GenRank 질문 원문`·`GenRank 엔티티 국립중앙박물관`, `#gap`에 GenRank 카테고리 places-travel·places-cultural·질문 링크, 머리말 `출처 GenRank.com` 링크, 푸터 `GenRank.com 열기` → 홈 GenRank 링크 1곳 → **8곳** |
| 저장한 장소(재방문 이유) | 첫 화면·장소 페이지 [저장] → `localStorage`(`4min110:{장소}`) → 첫 화면 **「저장한 장소」** 섹션에 걸음 수와 함께 표시(서버 전송 없음). 홈에 `data-place` 추가 |
| 재검수 | `check_build.py`(468쪽·깨진 링크 0·키 0)·`check_audit.py`·`build_logic_test.mjs`·`prototype_logic_test.mjs` 통과 · 라이브에서 저장→홈 목록 표시·`?state=error` 상단(y=76)·110박자 시작 동작 확인 · 320/360/390/430/768/1440px 가로 넘침 0 재측정 |

## 2차 제출 결과 (2027-01-02 11:26 KST)

- **GitHub 커밋 주소(심사 대상)**: https://github.com/k198km-hue/k198km-hue.github.io/commit/6c984b060a77d8d9a5c2a03b1bae4fc5eb030d89
- **배포 주소**: https://k198km-hue.github.io/4min-110bpm/ (동일) · **시연 영상**: https://www.youtube.com/watch?v=qNUOJW6Z7EA (동일, 재업로드 안 함)
- **작품 이름**: 4분 110박자 — AI가 추천한 300곳, 가장 가까운 AED까지 몇 걸음인가 (44자)
- **설명**: 1,982 / 2,000자 (`submission/description_v2.txt`) — API 엔드포인트·코드·샘플 경로·저장한 장소·GenRank 링크 보강 반영
- **AI 도구**: 403 / 500자 (동일)
- **상태 문구**: 「다시 제출했습니다. 오늘 추가 심사를 이미 해서 내일 0시(한국 시간)부터 심사합니다.」 · 「고친 작품을 받았습니다. 오늘 추가 심사를 이미 해서 내일 0시(한국 시간)부터 심사합니다. 그 전에 또 내면 마지막에 낸 작품을 심사합니다. 그때까지 앞선 점수와 공개 상태는 그대로입니다.」
- **다음 재심사 시작**: **2027-01-03 00:00 KST** (재심사 후 https://www.genrank.com/ko-kr/contest/works/dev/0993 에서 새 점수·심사평 확인)
- **확인 화면**: `downloads/genrank-0993-4min-110bpm-resubmitted-2027-01-02.png` · `evidence/06-genrank-0993-resubmitted-top.png`
- **커밋 이력 추가**: `6c984b0` (허브 루트 README·작품 README·API 샘플·코드 주석·홈 GenRank 링크·저장한 장소) ← **2차 제출 커밋(심사 대상)**

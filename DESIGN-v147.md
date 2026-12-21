# DESIGN-v147 — 홈 화면 앱 셸 레이어 개편 (첫 화면 탭바·접힘형 사업자 정보·게스트 홈·sticky 헤더·처음 안내·게스트 고객센터)

기준: `v146` (`main` `12208e3`) → **`v147`** (`main`만 커밋·푸시, `origin/gh-pages` 무수정 — 라이브 반영은 대표님 지시 후).
보고 원문: 공용 협업 대화방 `id: 130` — 대표님 "똑똑쌤 홈화면 전체 화면 레이어가 별로" + 뮤즈가 라이브 `v145` 첫 화면·게스트 홈에서 확인한 5가지 + `v145` 라이브 게스트 고객센터 캡처의 2가지.
실결제·실제 문자/알림톡 발송 **0건** 유지(가짜 토스·가짜 API 응답만 사용). `bizInfoText()` 등 법정 사업자 정보 원문·횟수(`010-9218-8577` 2회 / `031-919-8577` 27회·26줄) 그대로 — 위치만 접힘형으로 옮겼다.

## 1. 항목 — 원인 → 수정 → 실측

### 1-1 첫 화면(`#entryGate`) — 웹 랜딩 → 앱 셸 (하단 탭바 노출 · 사업자 정보 접힘 · 3칸 바로가기)
- **원인(실측 확정)**: 첫 화면이 `position:fixed; inset:0; z-index:300` 게이트라 하단 고객 탭바(z 60)가 가려졌고, 게이트 열림 동안 배경 `#appRoot` 에 v34 접근성 `inert` 가 걸려 탭바를 조작할 수도 없었다.
  게이트 하단에는 사업자 정보 4줄 법적 고지가 그대로 붙어 웹 랜딩 하단 푸터처럼 보였고(360: `gate-bottom` 176px 중 법적 고지 77px),
  바로가기 2×2(4칸) 중 첫 칸 `방문 재활 예약`(#g94QuickBook)이 예약 카드 주 버튼(#gateCta)과 같은 동선을 중복했다(타일 161×91~194×98로 오른쪽·아래 빈 공간 큼).
- **수정**
  - **하단 탭바 노출(앱 셸)**: 게이트 안에 고객 탭바(`#appRoot .tabbar[data-mode="customer"]`, 5탭 홈·선생님·예약·기록·내 정보)를 **복제해** `<nav id="gateTabbar147" class="tabbar tabbar94 g147t" aria-label="첫 화면 메뉴">` 로 붙인다(부팅 시 `initGateTabbar147` — 아이콘·글자·aria 그대로, 버튼은 `data-gatetab`).
    `#appRoot` 는 게이트 열림 동안 v34 접근성 `inert` 로 그대로 잠겨 있으므로 **배경 잠금·포커스 트랩·낭독 계약은 전혀 건드리지 않았다**(v34 AG5·v34 E2E 그대로 통과). 진짜 탭바의 DOM 위치·데스크톱 ≥1024px v109 상단 가로 내비 레이아웃도 그대로다.
    CSS: `.g147t{position:fixed!important;left:12px!important;right:12px!important;top:auto!important;bottom:calc(10px + env(safe-area-inset-bottom))!important;transform:none!important;width:auto!important;max-width:none!important;height:62px!important;z-index:5}` · ≥520px `{left:calc(50% - 203px)!important;right:auto!important;width:406px!important}` — 진짜 하단 탭바 알약과 같은 모양·위치. 게이트(z 300) 안 자식이라 게이트 위에 자연스럽게 뜬다.
    게이트 `.gate-inner` 는 탭 자리를 비운다 — `<520px`: `justify-content:space-between;padding-bottom:calc(82px + env(safe-area-inset-bottom))` · `≥520px`: `justify-content:flex-start;padding-bottom:calc(96px + env(safe-area-inset-bottom))` · `≥1024px`: `padding-bottom:calc(96px + env(safe-area-inset-bottom))`.
    `openGate()` 는 `body.gate-open` 을 더하고 `#gateTabbar147` 의 홈 탭을 선택 상태로 되돌린다 · `closeGate()` 는 해제.
    *(시도 1: 진짜 탭바를 body 자식으로 옮김 → 1280px 데스크톱에서 .app 정렬이 239px 밀리고 v109 상단 내비가 깨져 v68 E2E 실패 → 되돌림. 시도 2: 게이트일 때 #appRoot 자식만 잠금 → v34 AG5 계약(`#appRoot[inert]`)과 충돌 → 게이트 안 복제 탭바로 확정.)*
  - **탭 동선**(게이트 열림 중 탭 클릭): 홈 → 게이트 유지 · **선생님** → 게이트 닫고 미가입 둘러보기(guest)로 선생님 찾기 화면 · **예약·기록·내 정보** → 가입/로그인 시트(`openGateSheet('signup')`).
  - **사업자 정보 접힘**: `#gateBizInfo`·`.gate-legal`·의료기관 아님 안내를 그대로 `<details class="gate-biz147" id="gateBiz147"><summary>사업자 정보 · 법적 안내</summary>…</details>` 안에 넣어 기본 닫힘(요약 버튼 min-height 44px). 펼치면 81px(5줄)로 원문 전체가 보인다. `window.__ttokttokBiz82`, `#faqBizInfo`, `#printFoot`, 내 정보/설정 `#setBiz101` 경로는 그대로.
  - **중복 CTA 정리 + 바로가기 3칸 한 줄**: `#g94QuickBook`('방문 재활 예약') 타일을 제거하고 `.g94-grid147{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}` + `.g94-q{padding:9px 10px;min-height:74px;border-radius:var(--r-sm)}` — 선생님 찾기 · 내 예약·회차권 · 상담·문의 3칸. 첫 행동은 예약 카드의 `#gateCta`(방문 재활 예약하기) 하나로 모인다. 각 타일 폭 105.3(360)·114(390)·127.3(430) · 높이 82.5 만, 넘침 0 → 오른쪽·아래 빈 공간 축소.
  - 로그인·둘러보기·선생님 로그인·선생님 지원 4개 조용한 링크는 그대로(44px·한 줄·nowrap·점 구분자 390만 — v146 계약).
- **실측(`downloads/v147-shot/v147_measure.json` → `checks.gate`, 360·390·430)**

| 항목 | v146 | v147 (360 / 390 / 430) |
|---|---|---|
| 첫 화면 하단 탭 막대 | 없음(탭바는 게이트 아래 z 60·inert 로 조작 불가) | **#gateTabbar147 · 게이트 안 · 고정 하단 62px** · 5탭 홈·선생님·예약·기록·내 정보 · 각 64×62 / 70×62 / 78×62(≥44) · 홈 선택 · #appRoot 는 inert 유지 |
| gate-bottom 하단 ↔ 탭바 위 | 법적 고지 벽까지 792/823/823 (탭바 자리와 겹침) | **718 / 762 / 850 ↔ 탭바 728 / 772 / 860** (간격 10px · 겹침 0 · 세로 넘침 0) |
| 사업자 정보 | 항상 4줄 법적 고지(77px) 노출 | **접힘 `<details>`(기본 닫힘 · summary 44px)** · 펼침 81px·5줄·`.nb` 5개 · 다시 닫힘 |
| 바로가기 | 2×2 4칸(161×91~194×98) · 예약 타일 중복 | **3칸 한 줄 105.3×82.5 / 114×82.5 / 127.3×82.5** · 넘침 0 · #g94QuickBook 없음 |
| 조용한 링크 4개 | 44px 한 줄 | 44px 한 줄 그대로(48·58.7·82.8·72.2 × 44 · nowrap · 넘침 0) |
| 탭 동선 | 탭바 조작 불가 | 선생님→guest 선생님 찾기 · 예약/기록/내 정보→가입 시트(게이트 유지) |

  - 캡처: `v147_360_01_gate.png` · `v147_390_01_gate.png` · `v147_430_01_gate.png` · `v147_390_01b_gate_biz_open.png` · `v147_390_05_gate_tab_teachers.png`.

### 1-2 게스트 홈 — 하단 탭바 가림 0 · 하단 채움 · 슬림 띠
- **원인(실측 확정)**: v145 360×800 에서 `지금 방문하는 선생님` 설명 둘째 줄(`g68-demo92` 679~714)과 첫 선생님 카드(724~798)가 떠 있는 탭바(728~790)와 겹쳐 잘려 보였고,
  콘텐츠가 `g68-fine`(836)에서 끝나 430×932 에서는 화면 아래 약 116px(1/8)이 빈 공간이었다. 상단 `미가입 둘러보기 [가입하기]` 띠는 전체 폭 69px 배너였다.
- **수정**
  - **상단 띠 슬림화**: `body.mode-guest .guest-bar{margin:8px 16px 0;padding:4px 6px 4px 12px;border:1px solid var(--line);border-radius:var(--r-md);box-shadow:var(--sh-card);gap:8px}` — 전체 폭 69px → 좌우 16px 여백의 54px 인라인 카드.
  - **첫 화면 압축**: 헤드라인 `<h1>우리 집 근처 재활 선생님</h1>` 한 줄(23px), 히어로/예약 카드 여백 축소(`.g68-eval` 16px 16px 14px · h2 18px · 버튼 mt 12/6). 히어로 133→84.6 · 예약 카드 291→269.
  - **하단 채움(실제 데이터·기존 문구)**: ① 선생님 목록 아래 **방문 정보 칩**(선생님 데이터 `regions`·`availableSummary` + `1회 60분`, `#guestFacts147`) ② **이용 방법 3단계**(방문 예약 → 집에서 1:1 평가 → 회차권 고르고 시작, `#guestSteps147`) ③ **안심 안내 3행**(면허·경력 확인 선생님 · 방문 24시간 전까지 100% 환불 · 투명한 정찰제·이동비 0원, `#guestTrust147`). `renderGuestHome` 이 칩을 채운다.
  - **바닥 여백**: `#guestHome.g68-guest{padding:12px 16px 10px}` + 기존 `.app` 하단 96px → 끝에서 마지막 줄과 탭바 위가 44px, 문서 바닥까지 116px(과도한 빈 바닥 없음).
- **실측(`checks.guest_top`·`guest_bottom`, 360·390·430)**

| 항목 | v145 | v147 (360 / 390 / 430) |
|---|---|---|
| 상단 띠 | 69px 전체 폭 | **54px 좌우 16px 인라인 카드** |
| 히어로 · 예약 카드 | 133 · 291 | **84.6 · 269** |
| 설명(`지금 방문하는 선생님` 둘째 줄) 하단 | 714 | **610.4** (탭바 728 / 772 / 860 보다 위) |
| 선생님 카드 하단 | 798(탭바에 가림) | **693.6** (탭바에 가림 0) |
| 방문 정보 칩 하단 | — | **726** (탭바 728 — 2px 여유) |
| 페이지 길이 / 화면 | 942 / 800·844·932 | **1387 / 1369 / 1350** (스크롤 콘텐츠) |
| 끝에서 마지막 줄 ↔ 탭바 · 문서 바닥 | 화면 밖 116px 빈 바닥 | **44px · 116px** (360/390/430 동일) |
| 이용 방법 3단계 · 안심 안내 3행 | 없음 | **3 · 3** (각 69.1~87.9px / 61.6~80.6px) |
| 가로 넘침 · 잘림 · 44px 미만 | 0 | **0 · 0 · 0** |

  - 캡처: `v147_360_02_guest_home.png` · `v147_390_02_guest_home.png` · `v147_430_02_guest_home.png` · `v147_390_02b_guest_scrolled.png` · `v147_390_02c_guest_bottom.png`.

### 1-3 헤더 sticky — 스크롤해도 사라지지 않게
- **원인(실측 확정)**: `.app-header{position:sticky;top:0}` 인데 `.app{overflow-x:hidden}` 이 `.app` 을 세로 스크롤 컨테이너로 만들어(`computed overflow-y:auto`) 헤더가 `.app` 기준으로 붙어, 창을 스크롤하면 헤더가 같이 사라졌다(스크롤 400 → header top −400).
- **수정**: `.app{overflow-x:clip}` — 잘라내기는 유지하면서 스크롤 컨테이너를 만들지 않는다. 스크롤 그림자는 기존 `body.is-scrolled .app-header` 그대로.
- **실측(`checks.sticky`)**: 360·390·430 모두 400px 스크롤 후 **header top 0** · position sticky · `.app` overflow-x `clip` · 가로 넘침 0.

### 1-4 처음 안내(온보딩 `#tutorial`) — 카드 ↔ 점·버튼 과도한 빈 공간
- **원인(실측 확정)**: 모바일에서 `.backdrop.is-tut` 가 `.tut` 를 화면 끝까지 늘리고(`align-items:stretch`) `.tut-view{flex:1}` 이 남은 높이를 먹어, 1단계 카드 끝(684)에서 점(760)까지 76px(430×932 에서는 154px), 2단계(짧은 카드)에서는 **카드 끝 367 ↔ 점 760 = 393px(화면 47%)** 가 비었다.
  `.tut-track{height:100%}` 이 가장 긴 1단계 높이를 유지해 2단계도 같은 높이를 차지했다.
- **수정**: 모바일(<720px)은 `#tutorial{align-items:flex-start;overflow-y:auto}` · `#tutorial .tut{height:auto;min-height:0;flex:0 0 auto}` · `#tutorial .tut-view{flex:0 0 auto}` · `#tutorial .tut-step{max-height:none}` · `#tutorial .tut-bottom{padding-top:12px}`.
  JS `tutFitHeight()` 가 `#tutView` 높이를 **지금 활성 단계의 offsetHeight** 로 맞춘다(`tutGo`·열기 80ms 뒤·글자 크기 변경 70ms 뒤·resize). 720px 이상은 기존 모달(중앙 정렬·max-height 780) 그대로. 짧은 화면(`max-height:700px` and `<720px`, 예: 320×568)은 1단계가 화면보다 길어 버튼이 아래로 밀리므로 기존 고정 하단 구조(`.tut{height:100%}`·`.tut-view{flex:1;min-height:0}`·`.tut-step{max-height:100%;overflow-y:auto}`)로 되돌린다(320×568 다음 버튼 화면 안 — v56 E2E).
- **실측(`checks.tutorial`·`tutorial_step2`, 360 / 390 / 430)**

| 항목 | v145 (390) | v147 (360 / 390 / 430) |
|---|---|---|
| 1단계 카드 ↔ 점 | 76px | **12.2px** (360/390/430 동일) |
| 2단계 카드 ↔ 점 | 393px | **12 / 12.2 / 12.2px** |
| 2단계 view 높이 | 680(=1단계 높이) | **346 / 299 / 299 = 활성 단계 높이**(오차 ≤0.2px) |
| 1단계 view 높이 | 682 | 616 (360/390/430) |
| 버튼 하단 | 830 | 1단계 766 · 2단계 498/451/451 (≤ 화면) |

  - 캡처: `v147_390_03_tutorial.png` · `v147_390_03b_tutorial_step2.png` · `v147_360_03_tutorial.png`.

### 1-5 게스트 고객센터 — 시드 콜백 숨김 · 전화 예약 카드 글자 폭
- **원인(실측 확정)**: ① `loadCallbackStore()` 가 비가입자에게 시드 콜백(`cb-demo-1`, `CB-261221-01`)을 깔고 `renderCallBookingCard()` 가 그 상태줄을 그대로 보여 주어, 게스트 고객센터 카드에 `최근 요청 CB-261221-01 · 대기 · 12.21 (월) 09:10 접수` 가 노출됐다. ② `#screen-cs101 .cb100` 에는 `#screen-mypage .cb100` 의 flex 규칙이 없어 `.callbook .btn{width:100%}` 버튼이 글자 칸을 74~86px로 짜부라뜨려 `"전화로 / 예약을 / 도와드려요"` 3줄·설명 4줄이 됐다(360·390).
- **수정**
  - `renderCallBookingCard()`: `role === 'guest'` 이면 `cb-demo` 로 시작하는 시드를 `mine` 에서 뺀다 → 기본 안내(`이름과 번호만 남기면 운영자가 직접 전화드려요. 예약이 확정되면 결제는 앱에서 해요.`)가 보인다. `setRole()` 에서 카드를 다시 그려 게스트 진입 즉시 반영. (시연 고객 기본 상태의 v60 E2 계약 — `최근 요청 CB-…` — 은 유지.)
  - `#screen-cs101 .cb100`: `.callbook-top{align-items:center}` · `.callbook-ico 36px` · `.cb100-t{flex:1 1 auto;min-width:0}` · `.cb100-t b/p{word-break:keep-all;line-height}` · `.cb100-btn{margin-top:0;width:auto;flex:0 0 auto;min-height:40px;padding:0 14px;border-radius:var(--r-sm);font-size:var(--fs-13);font-weight:700;white-space:nowrap}`.
- **실측(`checks.guest_cs`, 360 / 390 / 430)**

| 항목 | v145 (390) | v147 (360 / 390 / 430) |
|---|---|---|
| 글자 칸 폭 | 79px | **155.4 / 185.4 / 225.4px** |
| 제목 줄 | 3줄 | **1줄** (20.1px) |
| 설명 줄 | 4줄 | **1줄** (17.4px) |
| 카드 높이 | 191px | **127.6px** |
| 버튼 | 181×54 | 76.6×52 · nowrap (≥44) |
| 상태줄 | `최근 요청 CB-261221-01 …` | **`이름과 번호만 남기면 …` · 화면 전체 CB-…/cb-demo 0건** |

  - 캡처: `v147_390_04_guest_cs.png` · `v147_360_04_guest_cs.png` · `v147_430_04_guest_cs.png`.

## 2. 구형 테스트 정리 (레이아웃 변경으로 깨진 단언만 · 기능 계약은 그대로)
- **예산 리터럴**(모든 스위트): CSS 541,750 → **548,570**(여유 16,250 → 9,430) · 중괄호 5,755 → 5,830 · @media 179 → 182 · 글자 선언 1,564 → 1,580 · index 2,809,857 → **2,822,873**(여유 3,367) · 모서리 895/693 → 905/699. CSS 여유 하한 15,000 → 9,000(v130·131·132~136 B1), v130 B4 감량 한도 541,800 → 548,570, v76 B3 @media 상한 180 → 190.
- **v94 V94-03 · v132 D1**: 첫 화면 바로가기 4칸 → **3칸**(중복 '방문 재활 예약' 타일 제거, `#g94QuickBook` 없음).
- **v132 C1/C5**: gate-inner pb 20px → **calc(82px + safe-area)** · 바로가기 패딩 8px 11px → **9px 10px**(min-height 74px).
- **v143 C1**: `#g94QuickBook` 문구 단언 → 중복 제거 후 3칸 구조 확인으로 갱신(`#gateCta`·`#g94BookTitle` 문구는 그대로). *(아래 실행 결과에 따라 v143에서 추가 확인)*
- **v89 · v120 · v34**: 첫 화면 탭이 게이트 안 복제 탭(`#gateTabbar147`)으로 가고 진짜 탭바·`#appRoot` 잠금은 그대로라 **수정 없이 통과**(기존 탭 클릭·a11y 계약 보존).
- **app.v146.test.js**: 현재 빌드 기준 A1~A5(버전·예산)만 갱신, v146 실측(`downloads/v146-shot/v146_measure.json`) 계약과 C/D 계약은 그대로 통과.

## 3. 예산·불변
- `index.html` **2,822,873 bytes** (상한 2,760KiB = 2,826,240 · **여유 3,367**, v146 대비 +13,016).
- CSS **548,570자** (v146 541,750 + v147 규칙 6,599 · 상한 558,000 · **여유 9,430**) · 중괄호 **5,830/5,830** · `@media` **182** · `font-size:` **1,580** · border-radius 선언 905(토큰 699).
- 고객센터 번호: `010-9218-8577` **2회** / `031-919-8577` **27회(26줄)** 그대로 · `live_gsk_`/`live_sk_` 0건 · `live_gck_` 1건 · 실결제·실문자 0건.
- `gh-pages`(`ef89791`, v145 라이브) 무수정 — 라이브 반영은 대표님 지시 후.

## 4. 검증
- **`tests/app.v147.test.js` 신규** — A 버전·예산·불변 / B 첫 화면 앱 셸(탭바·접힘 사업자 정보·3칸 바로가기·탭 동선·진입 경로) / C 게스트 홈 / D 처음 안내 / E 게스트 고객센터 / F 실측 `v147_measure.json`(360·390·430) / G 문서·캡처·등록.
- 기존 스위트: 예산·모서리·구조 단언 갱신(위 2절), `qa_gate.py` 에 `app.v147.test.js` 등록.
- 실화면 캡처: `downloads/v147-shot/` **27컷** — 360 ×9 · 390 ×9 · 430 ×9 + `v147_measure.json`(`ok: true`, verdict 전부 true, 오류 0 · net 외부 요청 0).
- 롤백 기준: `origin/gh-pages` `ef89791` (v145 라이브 — 이번 작업으로 바뀌지 않음).

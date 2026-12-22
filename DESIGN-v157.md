# 똑똑쌤 v157 — 뮤즈 P0·UI·접근성 마감 (id 244·246·248·249·251·253·259 + v156 검수)

기준: `main` v156(`8f39b79`) → v157. 라이브 `gh-pages`(`1fd413d`, v156)는 건드리지 않았다(완료 보고 후 메인에서 배포).
실결제·실문자·실알림톡·실서버 POST 0건(캡처·검증 모두 sslip 요청 가로채기 · 토스 SDK 스텁). `TT_PAY_CONFIG.mode === 'live'` 코드 · `live_gck_` 1곳 유지.
호칭 `작업치료사` / `물리·작업치료사` 유지(`재활치료사` 0건). 운영시간 문구 5곳·전화번호(`031-919-8577` 27회·26줄 · `010-9218-8577` 2회 · `070-8064-0647`) 그대로. `111동`/`4603` 0건 · `t1.daumcdn.net` 0건 · 공개 `index.html` `__TT_DEMO156__` 0건.

| 항목 | v156 | v157 | 상한/기준 |
|---|---|---|---|
| index.html | 2,757,567 B (여유 68,673) | **2,771,992 B (여유 54,248)** | 2,826,240 B · 여유 ≥30KB |
| CSS | 539,530자 (여유 18,470) | **542,050자 (여유 15,950)** | 558,000자 · 여유 ≥12,000 |
| CSS 중괄호 | 5,698 / 5,698 | **5,723 / 5,723** | 균형 |
| `@media` | 183 | **184** | ≤190 |
| `font-size:` | 1,542 | **1,548** | — |
| border-radius 선언 / 토큰 | 866 / 666 | **868 / 668** | — |
| CSS 주석 | 97 | **98** (v157 1) | 계약 주석 보존 |
| JS/HTML `/*` 마커 | 734 | **748** (v157 14) | ≤750 |
| 인라인 `style=` 속성(HTML 전체) | 229 | **229** (증가 0) | v156과 동일 |
| `demo.html` | 2,764,391 B | **2,778,816 B** (별도 정적 파일) | `build_demo.py` 재생성 · `main` 함께 커밋 |

## 1) [P0 · id:244] 선생님 찾기 퀵필터 가림 해소

- 원인: `#teacherQuick150`(`.chips.t94-quick150`)이 좁은 폭에서 가로 스크롤로 넘쳐 `hsSync`가 `.can-r`을 붙이고, `.chips.can-r{ -webkit-mask-image:var(--mask-r); mask-image:var(--mask-r) }`(검정→투명 그라데이션 마스크)이 걸렸다. WebKit 계열 일부 렌더 환경에서 스크롤 컨테이너의 `mask-image`가 **검은 띠**로 보이는 경우가 있어(뮤즈 캡처) 가림의 원인이 된다. Chromium headless에서는 재현되지 않았지만 구조적으로 제거.
- 수정(CSS): `#screen-teachers .chips{-webkit-mask-image:none!important;mask-image:none!important}` · `#screen-teachers .t94-quick150{flex-wrap:wrap;overflow:visible;row-gap:6px;position:relative;z-index:2;background:var(--bg);isolation:isolate}` · `.t94-quick150 .chip{position:relative;z-index:1}`.
  - 이제 5개 분류 칩 + 지역 칩이 줄바꿈으로 전부 보이고(스크롤·마스크 없음 → `can-r` 미적용), 세로 높이 98px. 390/360/430/1280 실측: 6개 칩 전부 `elementFromPoint`가 칩 자신, `maskImage:none`, `scrollWidth==clientWidth`, `wrap`.
- 캡처: `downloads/v157-shot/v157_{390,360,430,1280}_01_teachers_quick.png`.

## 2) [P0 · id:244] 게스트 '내 정보' 탭 오동작 수정

- 원인: 게스트가 '내 정보' 탭을 누르면 `guardScreen`이 `openGateSheet()`를 인자 없이 불러 직전 `SU_INTENT`를 재사용 → 앞서 선생님 로그인을 열었던 세션이면 **선생님 로그인 시트**가 열렸다.
- 수정:
  - `ROLE_DEF.guest.screens` 리터럴은 그대로 두고 `canAccessScreen`에서 `guest && mypage`만 허용 → 게스트 '내 정보' 탭이 실제 `#screen-mypage`로 열린다.
  - `#screen-mypage` 안에 고객용 안내 카드 `#mpGuestGuide`(제목 `내 정보는 가입하면 볼 수 있어요`, `가입 · 로그인`(`[data-guest-signup]`) → `openGateSheet('signup')`, `선생님 로그인`(`#mpGuestTeacher157`) → `openGateSheet('teacher')`)를 두고, `body.mode-guest #screen-mypage .tt46-cols{display:none}`로 데모 계정 내용을 가린다.
  - `enterGuest()`에서 `SU_INTENT='signup'` 리셋, `guardScreen`의 게스트 차단 시트도 `openGateSheet('signup')`으로 명시.
- 선생님 로그인을 열어도 `currentTab`은 `mypage` 그대로 → **Esc 닫으면 내 정보로 복귀**(홈으로 튀지 않음). jsdom·실측 모두 확인.
- 캡처: `downloads/v157-shot/v157_390_02_guest_mypage.png`.

## 3) [P1 · id:244·259] 지역 판정 · 지역 시트 정합성

- `regionMatch(province, district)` — 시·도만 고른 상태(`!district`)는 판정하지 않고 `{ available:false, needDistrict:true }`. 지역 시트 결과는 `시·군·구까지 골라 주세요` 안내(모집 중/바로 매칭 아님), `#regionGo` 버튼 없음.
- `bookSupplyOf(province, district)`도 시·도만이면 `null` → 예약 1단계 `syncBookScope`는 `{시·도} 시·군·구까지 선택해 주세요` 안내 + 다음 비활성(`syncBookNextState`), `validStep(1)`도 `시·군·구를 선택해 주세요.`로 차단. 시·군·구를 고르면 기존대로 `바로 매칭 가능`/`선생님 모집 중`.
- 지역 시트 상단(`#regionLead`)을 시·도 수(1개)가 아니라 **실제 바로 매칭 가능한 시·군·구 수를 동적 계산** — `regionReadyList157()` → `지금 2개 지역(일산동구·파주시)에서 바로 매칭할 수 있어요. 다른 지역은 대기 신청을 받아 선생님이 준비되면 연락드려요.` (선생님 데이터가 바뀌면 수·이름도 따라 바뀜).
- 캡처: `downloads/v157-shot/v157_390_03_region_sheet.png`.

## 4) [P1 · id:259] 홈 무료상담신청 시트(`#consult155Sheet`) 접근성·제목

- `DIALOG_ORDER`에 `'#consult155Sheet'` 추가 → **Esc로 닫힘**(다른 최상위 시트 다음, `#gateSheet`보다 위).
- 제목 `#consult155Title`에 `padding-right:54px; line-height:1.35; overflow-wrap:anywhere; word-break:keep-all`, 380px 이하 `font-size:calc(18px * var(--fs-scale))` → 360/390 실측: 제목 글자 오른쪽(283/260px) < 닫기 × 왼쪽(330/300px), 겹침 0 · 잘림 0.
- 캡처: `downloads/v157-shot/v157_{390,360}_04_consult_sheet_ctx.png`.

## 5) [P1 · v156 검수] 요금·이용 규칙 1번 가격표 `할` 열 잘림 수정

- 가격표에 `rules-price157` 클래스 추가, `table-layout:fixed` + 열 비율(회차권 17% · 정가 22% · 판매가 22% · 회당 21% · 할인 18%) + 패딩/글자 크기 조정. 회차권 칸은 `1회권`/`10회권`만(중복 `· 1회` 제거).
- 360/390 실측: `.rules-scroll155` `scrollWidth==clientWidth`(가로 스크롤 0), 5개 열 전부 노출, 15개 셀 `scrollWidth<=clientWidth`(잘림 0).
- 캡처: `downloads/v157-shot/v157_{360,390}_05_rules_price_table.png`.

## 6) [P1 · id:246] 선생님 지원 4단계 수수료 산식 차액 명확화 — 모든 노출처 통일

- 기준 산식: **고객 결제 90,000원 = 선생님 지급 70,000원 + 플랫폼 수수료 15,000원 + 운영·결제 5,000원**. (`feeOf(gross) = gross − payout = 20,000`이 실제 차감액 — 기존 `수수료(고정 15,000원)` 라벨이 5,000원을 숨겼다.)
- 통일한 노출처: 지원 4단계 안내(기존 문구 유지) · 정산 화면 하단 `* 고객 결제 90,000원 = …` · 운영자 정산 합계 안내 · 선생님 정산 카드 `플랫폼 수수료 (+ 운영·결제 5,000원)`·차감 안내 `수수료·운영 X원 차감(회당 20,000원 = 플랫폼 수수료 15,000원 + 운영·결제 5,000원)` · 수락 요청 카드 `수수료 15,000원 + 운영·결제 5,000원` · 선생님 내 정보 수수료 행 `플랫폼 15,000 + 운영·결제 5,000 (회당)` + 산식 줄(`#tpFeeEq157`) · 월별 정산 요약 행 `수수료·운영 (플랫폼 수수료 고정 15,000원 + 운영·결제 5,000원)` · 인쇄 명세서 발급줄 `수수료 고정 15,000원 · 운영·결제 5,000원` · 운영자 정산 셀 `수수료(고정 15,000원) + 운영·결제 5,000원` · 위탁계약 동의서 `고객 결제 90,000원 = 선생님 지급(기본 70,000원) + 플랫폼 수수료 15,000원 + 운영·결제 5,000원` · `TT_FEES` 주석.

## 7) [P1 · id:248·249·253] 문구 모순 정리

- **1회권 제공 기간 30일 → 90일 통일**: 상품 화면 사실줄·상품 정보(`#p101InfoTerm`)·예약 고지(`#bookInfoTerm93`)·상품 상세 시트 등 6곳 `결제일로부터 90일 이내 1회 60분 방문 완료`(평가 15분 30일은 유지). 규칙 문서의 `회차권 유효기간 구매일로부터 90일`과 일치.
- **FAQ Q5 지역 답변**: `지금은 고양시 일산동구·파주시에서 바로 매칭이 가능해요. 고양시 덕양구·일산서구와 그 밖의 지역은 선생님 모집 중으로 매칭 소식을 신청받아 선생님이 준비되는 대로 연락드려요…`. 요금·이용 규칙 §3도 같은 기준.
- **상담 신청 시트 모순 정리**: 실제로는 서버 전송·문자 발송이 없고 이 기기에만 저장되므로 — 설명 `남긴 연락처는 이 기기에만 저장되고, 바로 상담이 필요하면 전화 상담을 이용해 주세요.` · 안내 카드 2 `상담은 전화로 바로` · 버튼 `상담 신청 남기기`(완료 시 `상담 신청 완료`) · 각주 `남긴 연락처는 이 기기에만 저장되고, 이 화면은 실제 전송·문자 발송을 하지 않아요…` · 완료 토스트 `상담 신청을 이 기기에 남겨 두었어요. 구체적인 안내는 전화 상담으로 도와드려요.`. `연락드려요` 약속 문구 제거.
- **프로필 '예약 접수 시간' 클릭 충돌 해소**: 게이트 닫힘 상태에서 `bookSlot94`는 예약 준비 토스트·예약 마법사 대신 **고른 선생님·시간 맥락**(`임현수 선생님 · 12.23 (수) 09:30 희망으로 상담 신청을 남겨요.`)을 `#consult155Ctx`에 담아 상담 시트만 연다. 토스트 `지금은 상담 신청만 받고 있어요. 12.23 (수) 09:30 희망으로 상담 신청에 담아 둘게요.`. 프로필 각주도 `시간을 고르면 그 시간으로 상담 신청을 남길 수 있어요.`로 바꾸고, 선생님 시트 CTA·카드 예약 버튼·재예약의 '예약 시작/준비' 토스트도 게이트 닫힘 동안 상담 안내로 통일.
- **'가입 없이 결제까지' 잔재 정리**: 게이트 닫힘 동안 게스트 홈 배지 `지금은 상담 신청만 받아요`, 설명 `지역·불편한 곳만 남기면 상담 신청이 끝나요…`, 상품 상세 시트 구매 버튼 `상담 신청 · 오픈 알림 받기`, 게스트 토스트 `지금은 상담 신청만 받고 있어요.`로 전환(게이트 열리면 원래 문구로 복원 — `applyBookGate155` `data-gate-open-text`).

## 8) [P2 · id:244·251·259] UX·접근성·표기 마감

- **프로필 시간 슬롯 맥락 유실 방지**: `openConsult155(ctx)` + `#consult155Ctx`(선생님명 · 날짜/시간).
- **고객센터 공지 진입 복구**: `#screen-cs101`에 `#csNotice101`(공지사항) 행 추가 → `openNotifSheet()`. 게스트는 제목 `공지사항 · 안내`, 상시 안내 카드만 표시(시연 예약 알림·예약 보기 CTA 숨김).
- **FAQ 약관 탭 스크롤 상단 복귀·접힘 복구**: `[data-terms]` 클릭 시 `#faqSheet .sheet-scroll` `scrollTop=0`. 중복 상시 노출이던 `#faqBizInfo`는 `hidden`(접힘 `#gateBiz147` 안의 `#gateBizInfo`만 노출).
- **선생님 로그인 배경 비침 해소**: `#gateSheet.auth64`·`.auth64-panel` 불투명 `var(--surface)!important` + `backdrop-filter:none!important` (실측 배경 rgb(255,255,255)).
- **탭 전환 시 토스트 잔존 제거**: v152 `hideToastNow()` 계약 유지 — 검색 무결과 토스트 후 탭 이동 시 `.is-on`·`body.toast-on` 0(jsdom 확인).
- **상품 라디오 화살표 키 이동**: `#passList`(`role=radiogroup`) · `.pass`에 `role=radio aria-checked` · `#passList`/`.p101-opts`에서 ArrowLeft/Right/Up/Down·Home/End로 선택 이동+포커스. `#screen-product` 1회권→ArrowRight→10회권(합계 900,000원) 확인.
- **내정보→선생님 로그인 Esc 복귀**: `[data-role-switch="therapist"]`에서 `teacherAuthorized()`가 아니면 역할을 바꾸지 않고 선생님 로그인 시트만 연다 → Esc 닫으면 보던 화면(내 정보) 유지. 게스트 내 정보 안내의 `선생님 로그인`도 동일.
- **'다음 예약' 시간 콜론**: `TtFmt.time()`이 4자리 `1030`도 `10:30`으로 정규화 · `renderBookNext101`/`bcalCardHtml`에 적용.

## 검증 요약

- **JSDOM 전 스위트 105/105 exit 0**(`qa_gate.py` `JSDOM_SUITES` 105개 — 기존 104개 + 신규 `app.v157.test.js`). 신규 v157 스위트 **53 통과 / 0 실패**.
- **`app.test.js` 1,186 통과 / 0 실패**(APP_PART 1 337 · 2 310 · 3 286 · 4 253) — 최종 빌드에서 재실행.
- `format_scan_v51.py --gate` **어긋난 표기 0건**(화면 37곳 · 글자 노드 1,568).
- `contrast_v45.py` **4폭(375 · 768 · 1024 · 1280) 본문·UI 경계 대비 위반 0건** — 선생님 로그인 시트 `.su-note`·#suSwitchLead144 도 `--su-sub`로 올려 AA 통과.
- `e2e_chromium.py` **표준 세트 903 통과 / 0 실패**(base 404 · v35+v93 134 · v65+v79 130 · v66+v89+v112 176 · v98 59).
- 캡처: `downloads/v157-shot/` 11컷 + `v157_measure.json`(ok true · verdict quick/guest_mypage/region/consult/rules/cs_notice 전부 true · 오류 0).
- `demo.html`은 `build_demo.py`로 `index.html`에서 재생성해 `main`에 함께 커밋.
- 커밋: `main` 푸시(`origin/gh-pages` 수정 없음).

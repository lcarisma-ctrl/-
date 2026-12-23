# 똑똑쌤 v159 — v3 틀 전면 이관 (환자 앱 본체 교체 + v158 운영 기능 연동)

기준: `main` v158(`0969e57`, 롤백 태그 `backup/v158-main`) → v159.
라이브 `origin/gh-pages`(`1947fd9`, v158)는 이 작업에서 건드리지 않았다(완료 보고 후 메인에서 배포).

## 0. 구조

| 파일 | 내용 | 비고 |
|---|---|---|
| `index.html` | **환자 앱** — 뮤즈 v3 틀(하단 5탭 홈·찾기·기록·상담·마이 + 스택 화면, 플로팅 글래스 탭바, 글자 크기 3단, 자가 측정 2종) + v158 운영 기능 | `src/v3/` 번들(단일 파일, 외부 CDN 없음) |
| `ops.html` | **선생님·관리자 앱** — v158 원본을 그대로 빌드 | `backup/v158-main:index.html`과 **바이트 일치(b0edfe56…)** — 기존 기능 무수정 |
| `demo.html` | v158 시연용 미리보기(별도 파일) | `ops.html`에서 `build_demo.py`가 생성 · v158과 md5 일치(947233ab…) |
| `src/v3/` | 환자 앱 소스: `index.template.html` · `styles/{tokens,components,screens}.css` · `js/{app,data,icons,sheets}.js` · `js/core/{api,auth,store,pay}.js` · `js/screens/*.js` | v3 시안(`work/ttokttok-next`)의 CSS·구조를 그대로 계승 |
| `assets/` | `hero-home.jpg` · `fonts/PretendardVariable.woff2` 추가(공용) | `logo-180.png`·`Pretendard-{Regular,Bold}.woff2` 기존 |
| `build.py` → `build_v3.py` | `src/v3` → `index.html`(CSS·JS 모듈을 단일 IIFE 번들로 인라인) · `src/app.template.html` → `ops.html` | `python3 build.py` 한 번으로 전부 |
| `tests/v3_verify.py` | v159 전수 QA (Playwright, 93항목) | `python3 tests/v3_verify.py` |

`build_v3.py` 번들러: ES 모듈의 `import`/`export`를 `__imp('모듈')`/`__def('모듈', …)`로 바꿔 각 모듈을 자기 함수 스코프에 넣는다. 의존 순서
`icons → data → core/api → core/auth → core/store → core/pay → sheets → screens/* → app`. 앱 코드는 v3 시안과 같은 파일 구조(모듈)로 유지되면서 산출물은 `index.html` 한 파일이다.

## 1. v158 운영 기능 ↔ v159 연결표

| 기능 | v158 | v159 (v3 화면 그대로) |
|---|---|---|
| 로그인/회원 | 휴대폰 OTP `/api/otp/send`·`/api/otp/verify`, `ttokttok_auth_session_v1`·`ttokttok_signup_v1` | `core/auth.js` — 같은 저장 키로 세션 저장(ops.html 로그인과 공유). 마이 프로필 `로그인` → 시트 3단(번호 → 6자리 → 첫 로그인 이름). 게스트 안내 카드 유지 |
| 지역·검색·필터·찜 | `ttokttok_role_v1`, 지역 목록, 찜 | v3 찾기 화면 그대로. 찜은 `ttokttok_v3_state_v1.favs`에 저장(새로고침 유지) |
| 예약 저장 (`bookings`, `none→requested→confirmed`) | `/api/intake/booking`·`/api/intake/mine`·`/api/intake/change`, `account.bookings` | `core/store.js` `state.bookings[]`(같은 필드명: `status`, `partnerId`, `planId`, `dateIso`, `time`, `name`, `phone`, `addr`, `memo`, `serverId`, `orderId`, `paymentStatus`). 제출 → `POST /api/intake/booking` → `requested`. 로그인 세션으로 `POST /api/intake/mine` → 서버 상태 `confirmed`를 `confirmed`로 반영(예약 확정 상태로 보기 시안 전환 삭제) |
| 토스페이먼츠 실결제 (`p1` 90,000 · `p10` 900,000) | `TT_PAY_CONFIG`(mode `live`, `live_gck_c19Dp…`), `POST /api/pay/order` → `TossPayments.requestPayment` → `?payment=success` → `POST /api/pay/confirm` | `core/pay.js` 같은 값·같은 순서. 2단계 `90,000원 / 900,000원 결제하고 예약 요청하기` → 주문 생성 → 결제창 → 복귀 시 금액 대조 → 승인 확인 → 예약 `paid` 저장 + 이용권(p1 1회 / p10 10회, 90일) 적립. 실패(`?payment=fail`)·금액 불일치·타임아웃은 2단계 오류 패널. 4·8·12회권은 상품·코드 모두 없음 |
| 마이: 예약·이용권·포인트·환불·공지·FAQ·약관·사업자 | 계정·회차권·환불 정책·공지·약관·사업자 정보 | 마이 지갑(남은 이용권/포인트/무료 평가) + 시트: 예약 내역(실제 저장분) · 이용권 · 포인트(10회 완주 45,000P) · 취소·환불 정책 · 공지사항 6 · 이용약관·정책 · 사업자 정보 · FAQ(상담 탭 7) · 사업자번호 225-05-54959·통신판매업 제2026-경기파주-4962호 |
| 상담·채팅 확정 흐름 | 상담 로컬 저장 | `none`/`requested`: 잠금 카드(`예약 확정 후 선생님 채팅이 열려요`) + 카카오톡 채널(`pf.kakao.com/_RiTxmX`) + 전화 문의 남기기. `confirmed`: 담당 선생님 1:1 채팅방(빈 시작 안내·빠른 질문 4·첨부 안내, 가짜 답변 0). 채팅은 `ttokttok_v3_state_v1.chat`에 저장 |
| 전화 문의 남기기 → 대표님(관리자 문의함) | (로컬 저장만) | **실제 전달 경로**: `POST /api/intake/booking` payload `{ passId:'consult', passName:'전화 문의', field:<유형>, wishTime:'<유형> · <통화 희망>', symptoms:'[전화 문의] <내용>', note, name, phone, source:'consult' }` → relay가 `state/intake/bookings.jsonl`에 행 저장 + 대표님 알림(`_notify`, dry_run) → 운영 콘솔(ops.html) 「예약·문의 목록」(`#adminIntake80` ← `GET /api/intake/list`)에 표시. 완료 패널에 문의 번호 표시. relay.py·DB 스키마 무수정 |
| 선생님 지원·홈·일정·정산·배상책임보험 | `#partnerWizard`·`#partnerInsure158`·`screen-tp-*` | 마이 `똑똑쌤 선생님 지원하기` 시트 → `ops.html#screen=partner` (지원서 1~4단계·`회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다`·FAQ). 승인된 선생님 번호 로그인 시 ops.html 선생님 홈·일정·정산 |
| 관리자 기능(예약·결제·문의함·선생님 심사·채팅) | `screen-admin`·`adminIntake80` | `ops.html` 그대로(관리자 계정 로그인 → 운영 콘솔). v159 환자 앱 예약·문의가 같은 relay 저장소를 보고 있어 목록에 함께 표시 |
| 문구 중복 | — | `파트너 선생님 A 선생님이 방문해요` → `파트너 선생님 A가 방문해요` (`ctx.teacherSubject/teacherAnd` — `선생님`이 이미 있으면 붙이지 않고 받침에 맞춰 조사) |

## 2. 데이터 모델 (`localStorage`)

- `ttokttok_v3_state_v1` — v159 환자 앱 상태: `{ favs[], homeRegion, find, reservation, bookings[], passes[], points, evalUsed, chat, tools, consult, regionNotice[], profileName }`
  - `reservation` = 현재 예약(활성) 한 건: `{ id, serverId, orderId, status, partnerId, planId ('eval'|'once'|'pack'), dateIso, time, name, phone, addr, memo, pay, amount, paymentStatus ('free'|'paid'), method, receiptUrl }`
  - `bookings[]` = 예약 내역 전체(같은 모양 + `status: requested|confirmed|canceled|completed`)
  - `passes[]` = `{ id, passId('p1'|'p10'), name, total, remaining, purchased, expire(+90일), amount, status }`
- `ttokttok_v3_pending_pay_v1` — 토스 결제창으로 넘어가기 전 주문 초안(복귀 시 대조·실패 복원)
- v158과 같은 키(공유): `ttokttok_auth_session_v1` · `ttokttok_signup_v1` — ops.html(선생님·관리자 앱)과 같은 출처에서 로그인을 공유
- 노출: `window.__ttokttok` (`state`, `reservationStatus()`, `statusLabels`, `syncMine()`, `user()`, `payConfig`, `payIsLive`, `allowedPass`, `apiBase`, `opsUrl`)

예약 상태값은 v3 시안 `DESIGN.md §1` 그대로 `none / requested / confirmed`이며 `#app[data-reservation-status]`로 노출한다.
서버 `/api/intake/mine` 상태 매핑: `received·contacted·assigned·rescheduled → requested`, `confirmed → confirmed`, `canceled → canceled`, `done·completed → completed`, `no_show → noshow`.
취소: 로그인+serverId 있으면 `POST /api/intake/change {action:'cancel'}`, 없으면 기기에서만 취소(무료 평가는 재사용 가능으로 되돌림).

## 3. 확정 정책 · 가드 (index.html 기준)

- `40분 무료 평가`(번호당 1회) · 1회 60분 `90,000원` · 10회 이용권 `900,000원` · 완주 시 `45,000P` · 유효기간 `90일` · `방문 24시간 전까지 100% 환불`
- 배상책임보험 `회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다` · 사업자 `똑똑쌤`·`225-05-54959`·`제2026-경기파주-4962호`
- 금지어 13종 0건: `접수` · `리커버리온` · `재활치료사` · 단독 `작업치료사` · `4·8·12회권` · 가상 실명 · `★/평점` · `누적 방문` · `111동/4603` · `t1.daumcdn.net` · `031-919-8577`/`tel:` · `시안` · `__TT_DEMO156__`
- 실결제 설정: `mode:'live'` · 공개 키 `live_gck_c19DpEKLutW8F0TKYwCOGUp7wcx3LJc8eG` · `allowedPasses:['p1','p10']` · 비밀 키(`live_sk_`/`live_gsk_`) 0건 · 주소 `https://49-247-132-133.sslip.io`
- ops.html은 v158 그대로(고객 화면·관리자 콘솔 포함)이며 환자 앱은 ops.html을 iframe으로 섞지 않는다.

## 4. 검증 (`tests/v3_verify.py` — 93 / 93 통과)

- 정적: `index.html` v159·실결제 설정·금지어 13종 0·필수 문구 66종 존재, `ops.html` = `backup/v158-main:index.html` md5 일치, `demo.html` = v158 데모 md5 일치
- 390×844 @2x(네트워크 가로채기 — 실제 문자·실결제·실서버 쓰기 0건, 외부 요청은 relay·`js.tosspayments.com`만):
  홈(히어로·신뢰 바·6타일·파스텔 자가측정·가격 카드) → 찾기(4명·찜 저장·새로고침 유지·검색·필터 검증 전 안내·초기화) → 상담 확정 전 잠금 카드 → 상세(3지표·자격과 검증·후기 빈 상태·채팅 잠금 시트·문의 이동) → 예약 2단계(3상품·휴무 비활성·빈 제출 오류) → 무료 평가 `POST /api/intake/booking(passId eval)` → 완료 `requested` → 1회권 `POST /api/pay/order(p1·90000)` → `TossPayments.requestPayment`(live_gck_, `?payment=success`) → 복귀 `POST /api/pay/confirm` → 완료 `paid` + 이용권 1회 적립 → 10회권 `p10·900000` → 결제 실패 복귀(2단계 오류 패널) → 로그인 OTP(발송·확인·이름) → `/api/intake/mine` → `confirmed` → 상담 채팅 카드·채팅방(내 말풍선만, 가짜 답변 0) → 전화 문의 `passId consult` 전송·완료 패널(문의 번호) → 마이 시트 7종 · 지원하기 `ops.html#screen=partner` → 글자 크기 `아주 크게` 8개 라우트 가로 넘침 0px → 기록 탭 → 로그아웃.
  콘솔·페이지 에러 0 · 요청 실패 0 · 가로 넘침 0px.
- PC 1280×800: 홈·찾기 가로 넘침 0, 콘솔 에러 0.
- 선생님·관리자 앱(ops.html, 검증 도구 플래그 `__TT_DEVTOOLS__` + `?test=1`로 역할 이동): 지원서(배상책임보험 안내) → 선생님 홈 → 정산 → 일정 → 운영 콘솔(오늘 방문·배정·상담·정산·`#adminIntake80`).
- 캡처: `/workspace/downloads/v159-shot/` 19장 `v159_390_01_home.png` … `v159_390_18_ops_admin.png` · `v159_1280_15_home_pc.png`
- 보고서 JSON: `tests/_v3_verify_report.json`

## 5. 배포 (gh-pages)

`origin/gh-pages`는 아직 v158이다. 배포 시 기존 파일에 더해 아래를 교체·추가한다:
- `index.html` ← v159 환자 앱 (246,790 B)
- `ops.html` ← v158 선생님·관리자 앱 (2,782,658 B — 현재 라이브 `index.html`과 바이트 동일)
- `demo.html` ← 유지(v158과 동일 파일)
- `assets/hero-home.jpg` · `assets/fonts/PretendardVariable.woff2` 추가 (기존 `assets/logo-180.png`·`Pretendard-{Regular,Bold}.woff2` 그대로)
- 롤백: `backup/v158-main`(`0969e57`) · `backup/v158-gh-pages`(`1947fd9`)

## 6. 남은 것

- 예약 확정 알림(문자/알림톡) 발송 — relay `_notify`는 `dry_run` 유지, 잔액 0원.
- 실시간 채팅(선생님 답장·읽음·첨부) — 현재 환자 메시지는 기기 저장만(정직 안내). 선생님 쪽 채팅은 ops.html v158 그대로.
- 일정 변경: 상담 탭 문의로 요청(서버 `reschedule` 액션은 준비돼 있음, 화면은 취소만 구현).
- 10회 완주 45,000P 적립 트리거(방문 완료 처리) — 운영 콘솔에서 방문 완료를 기록하는 단계가 아직 없다.
- 실제 선생님 프로필·사진·후기 데이터 입력(현재 `파트너 선생님 A~D` 슬롯, `프로필 심사 중`).

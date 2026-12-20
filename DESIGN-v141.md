# 똑똑쌤 v141 — 실결제 연동 코드 준비 (TT_PAY · 10회권 · 비회원) (2026-12-20)

> v140(`main` `20caffe`)에 이어 `main` 브랜치에서만 작업·커밋했습니다.
> **`origin/gh-pages`(라이브 v116, `4aa294d`)는 수정·푸시하지 않았습니다.** 실제 토스 라이브 결제 호출·과금도 없습니다.
> 고객센터 번호(`010-9218-8577` 2회 / `031-919-8577` 27회·26줄)·가격(회당 90,000원 · 첫 방문 평가 무료 · 10회권 900,000원 · 보호자 5% 45,000P)·
> 환불(24시간 전 100% / 이내 50%)·`dry_run`·v134~v136 신규 가입 초기화/시연 분리·시드(`TT-261021-7302`)·단일 파일 구조·
> **본문 15px 상향(대표님 승인 대기)** 은 **한 글자도 바꾸지 않았습니다** — `font-size` 선언 **1,563개**, `border-radius` 계열 **894선언/토큰 692**, CSS 토큰 505/579 그대로.
> 측정·캡처 도구: `tmp/v141_apply.py`(템플릿 적용) · `tmp/v139_probe.py`(Playwright Chromium 3폭 × 7화면, `downloads/v141-shot/v141_measure.json`) ·
> `tmp/v141_pixdiff.py`(`downloads/v141-shot/v141_pixel_diff.json`) · `tmp/v141_tests_update.py`. `tmp/` 는 커밋하지 않았습니다.

**3줄 요약**
1. **`TT_PAY_CONFIG`·`TT_PAY` 모듈을 추가하고 기본값을 `mode: 'test'`(안전 모드)로 유지** — `apiBase https://49-247-132-133.sslip.io` · `liveClientKey live_gck_c19DpEKLutW8F0TKYwCOGUp7wcx3LJc8eG` · `testClientKey test_gck_docs_Ovk5rk1EwkEbP0W43n07xlzm` · `allowedPasses ['p1','p10']` · `cardReviewNotice true`. `TT_PAY.createOrder()` → `POST /api/pay/order`, `TT_PAY.confirm()` → `POST /api/pay/confirm`(같은 주문 중복 호출 가드·성공 결과 캐시·504/네트워크 타임아웃 안전 안내+주문번호 유지). `mode: 'live'` 한 줄로 실결제 전환.
2. **`mode: 'live'` 경로 완성** — 4·8·12회권(`p4`·`p8`·`p12`) 노출·결제 차단(`allowedPasses` 기준, 로컬 쿠폰·등급 할인 0원 고정), 10회권(`p10` 900,000원)은 `buyPass()`가 로컬 즉시 적립 데모 대신 `TT_PAY.createOrder({passId:'p10', kind:'pass'})` → 토스 결제창 → `tossReturn86` → `TT_PAY.confirm` 성공(`status === 'DONE'`) 뒤에만 회차권 10회·45,000P 적립. 예약(회원·비회원)도 클라이언트 금액 대조만으로 완료하지 않고 confirm DONE 뒤에만 예약 완료·`intakeId` 기록(회원은 `serverId`·`tossLive`, 비회원은 `completeGuestBooking86`), 같은 주문 새로고침은 중복 예약 없이 “이미 결제가 완료된 주문”으로 안내.
3. **국민·현대카드 심사중 안내(실결제+`cardReviewNotice`일 때만)를 결제 화면(`#tossBankNotice`)·상품 안내(`#bookInfoBankNotice141`)·10회권 시트(`#pass97BankNotice`)·상품 상세(`#productBankRow141`)·카드 거절 오류에 노출**하고, 회원 탈퇴(`account/delete`) `legalRetention` 문구를 relay v2.6 표현(“결제·취소 기록은 전자상거래법에 따라 5년 보관(마스킹된 주문 기록)”)과 일치시켰습니다. 신규 `tests/app.v141.test.js` **73항목**(모의 fetch) · 기존 86개 테스트 버전·예산 갱신.

## 0. 전후 수치

| 항목 | v140 | v141 | 증감 |
|---|---:|---:|---:|
| `<style>` 길이 | 539,761자 | **539,761자** | 0 (CSS 무변경) |
| CSS 예산 여유(상한 558,000) | 18,239자 | **18,239자** | 0 (목표 18,000 이상) |
| `@media` / 중괄호 | 179 / 5,733·5,733 | 179 / 5,733·5,733 | 0 |
| `index.html` | 2,809,945B · 39,898줄 | **2,823,820B** | +13,875B (2,760KiB=2,826,240B 여유 **2,420B**) |
| 템플릿 바이트 | 2,771,407B | 2,785,282B | +13,875B |
| CSS 변수 고유 이름 / 정의 / 미사용 / 미정의 | 505 / 579 / 4 / 0 | **505 / 579 / 4 / 0** | 0 |
| `font-size` 선언 | 1,563 | **1,563** | 0 (15px 미적용) |
| `border-radius` 계열 선언 / 토큰 사용 | 894 / 692 | **894 / 692** | 0 |
| 고객센터 번호 | 010 2회 / 031 27회(26줄) | **010 2회 / 031 27회(26줄)** | 0 |
| `live_gck_` 리터럴 | 0 | **1** (`TT_PAY_CONFIG.liveClientKey`) | +1 (`live_sk_`/`live_gsk_` 0) |
| `test_gck_docs_` 리터럴 | 1 | **2** (기존 `TOSS86_DOC_KEY` + `TT_PAY_CONFIG.testClientKey`) | +1 |

- **HTML 예산(2,760KiB)**: v140 잔여 16,295B 안에 들어가도록 v141 추가 코드를 압축(+15,978자)하고, 코드·문구 무변경으로 미사용 대형 내부 설명 주석 12개 블록(`v39`·`v32`·`v116`·`v106`·`v104`·`v93`·`v59`·`v23`·`v53`·`v48`·`v60`·`v88` 머리글)을 한 줄로 압축해 바이트를 확보했습니다(동작·문구·화면·CSS 영향 0, 픽셀 차 0으로 확인).
- 브라우저 계산 토큰 487개(v140 실측) 그대로 — CSS 를 건드리지 않았습니다.

## 1. 전환 방법 — 설정 한 줄 + 서버 스위치 한 줄 (단 2줄)

1. **앱(`src/app.template.html`)**: `var TT_PAY_CONFIG = { mode: 'test', … }` → `mode: 'live'` 로 바꾸고 `python3 build.py` 재빌드·`main` 커밋(배포는 대표님 승인 후 별도).
   - `mode: 'live'`가 되면 `tossKey86()` 기본값이 `liveClientKey`(`live_gck_c19DpEKLutW8F0TKYwCOGUp7wcx3LJc8eG`)로 바뀌고, `?tosskey=`·저장값 덮어쓰기는 **`test_gck_` 키만** 허용합니다(다른 `live_gck_` 무시).
   - `cardReviewNotice: true`는 국민·현대카드 심사중 안내 토글입니다. 심사 완료(계약일 2026-12-15, 최대 10~14영업일 ≈ 2027-01-02 전후)되면 `false` 한 줄로 안내를 끕니다.
2. **국내 서버 `/opt/solapi/.env`**(대표님이 `TT_TOSS_SECRET_KEY`를 vault로 넘긴 뒤): `TOSS_SECRET_KEY=<시크릿 키>` 등록 + `PAY_ENABLED=0 → 1` 로 바꾸고 `systemctl restart solapi-relay` → `/health`의 `version:"2.6"`·`pay.key_configured:true` 확인.
   - 시크릿 키가 없거나 `PAY_ENABLED`가 0이면 서버 `relay.py v2.6`이 503(`pay_not_configured` / `pay_disabled`)로 막고, 앱은 안전 안내만 보여 줍니다(fail-closed).

## 2. `TT_PAY_CONFIG` · `TT_PAY` (v86 토스 모듈 확장)

| 항목 | 값 / 동작 |
|---|---|
| `TT_PAY_CONFIG.mode` | **`'test'`(기본)** — 기존 테스트 키·클라이언트 금액 대조·시연 결제 그대로. `'live'` — 실결제 경로 |
| `apiBase` | `https://49-247-132-133.sslip.io` (relay v2.6, nginx `/api/` 프록시) |
| `liveClientKey` / `testClientKey` | `live_gck_c19DpEKLutW8F0TKYwCOGUp7wcx3LJc8eG` / `test_gck_docs_Ovk5rk1EwkEbP0W43n07xlzm` |
| `allowedPasses` | `['p1', 'p10']` — 실결제 판매 상품. `eval`(0원)은 Toss 대상 아님(기존 무료 평가 경로 유지) |
| `cardReviewNotice` | `true` — 국민·현대카드 심사중 안내 토글(실결제에서만) |
| `TT_PAY.createOrder(payload)` | `POST {apiBase}/api/pay/order` (15초 타임아웃). 응답 `orderId`·`amount` 필수 확인 |
| `TT_PAY.confirm(payload)` | `POST {apiBase}/api/pay/confirm` (25초 타임아웃). `{paymentKey, orderId, amount}` 검증 → **성공은 `ok===true && status==='DONE'`** 이며 응답 `amount`가 요청과 같을 때만 인정 |
| 중복 호출 가드 | 같은 주문번호로 승인 요청이 진행 중이면 **같은 promise 반환(fetch 1회)**, 이미 DONE이면 **재호출 없이 결과 반환**, 다른 paymentKey·금액이면 `order_already_used` / `confirm_in_progress` |
| 타임아웃·네트워크 오류 | HTTP 504·`toss_timeout`·네트워크 실패 → “결제가 아직 확인되지 않았어요. 잠시 뒤 다시 시도해 주세요. 주문번호는 그대로예요.” 등 안내 + 주문번호 화면 유지(초안·주문 기록 보존, 재시도 가능) |
| 오류 문구 | `TT_PAY.errorText(err)` — `amount_mismatch`·`not_payable`·`pay_disabled`·`toss_error`·`confirm_in_progress` 등 사람 말 매핑 |

## 3. `mode: 'live'` 결제 경로

### 3-1. 예약(회원·비회원) — 1회권 90,000원
1. 3단계에서 `#passList`는 `eval`(무료) + `p1`만 노출 (`p4`·`p8`·`p12`는 `renderPasses` 필터·`passById()` null·`payBtn`·`completeBooking` 이중 차단). 로컬 쿠폰·등급 할인은 0원 고정(`loyaltyDiscountFor`·`couponDiscountFor`·쿠폰 칩 숨김) — 서버 정찰가와 일치.
2. `#payBtn` → `__ttokttokBook86.pay()` → `tossBookPayLive141(total)`:
   - `TT_PAY.createOrder({orderId, passId:'p1', amount:90000, kind:'booking', name, phone, region, symptoms, wishTime, dateIso, time, localNo, note})` — 서버가 준 `orderId`·`amount`로 위젯 `setAmount`·`requestPayment`(금액은 위젯에만, 기존 계약 유지).
   - `T86.paying` 가드로 버튼 이중 클릭 시 주문·결제창 요청 1회.
   - 초안(`ttokttok_draft_v32_booking`)에 `orderId86`·`payTotal86`·`payKind141` 저장 → 리다이렉트 후 복원.
3. `?payment=success&paymentKey&orderId&amount` → `tossReturn86()` → `tossLiveReturn141()`:
   - 클라이언트 금액이 기대 금액과 다르면 **confirm 호출 없이** `#payResult141 data-state="mismatch"`(확정 안 함).
   - “결제를 확인하고 있어요…” 표시 → `TT_PAY.confirm()` → **`status === 'DONE'` 성공 뒤에만** `completeBooking()` / 비회원 `completeGuestBooking86()`.
   - 회원: 예약번호 = `orderId`, `payMethod:'토스페이먼츠'`, `tossLive{orderId, paymentKey, amount, status, method, easyPay, approvedAt, receiptUrl, intakeId}`, `serverId = intakeId`(서버가 confirm 때 만든 `bookings.jsonl` 행 — 앱은 `/api/intake/booking` 재전송 안 함), 영수증 `method:'토스페이먼츠'`·`orderId`·`receiptUrl`, 회차권 발급.
   - 비회원: `ttokttok_guest_bookings_v1`에 `payMethod:'토스페이먼츠'`·`paymentStatus:'paid'`·`serverId`·`tossLive.intakeId`, 완료 화면 “토스페이먼츠 결제 완료”·“접수 완료 · BK…”. `tossTest`는 남기지 않음.
   - 새로고침·재진입: 같은 `orderId` 예약이 이미 있으면 예약을 다시 만들지 않고 `#payResult141 data-state="already_done"`(“이미 결제가 완료된 주문이에요.”).
   - 실패(504·네트워크·토스 오류): 예약·회차권 없음, `data-state="timeout|failed"`, 주문번호 유지, 초안 보존. `REJECT_CARD_COMPANY`면 국민·현대 안내 덧붙임.

### 3-2. 10회권(`p10` 900,000원) — 상품 시트에서 결제
- `#pass97Sheet`의 `buyPass()`가 `mode === 'live'`에서 로컬 즉시 적립 데모 대신 `payPassLive141()`:
  `TT_PAY.createOrder({passId:'p10', amount:900000, kind:'pass'})` → 주문 기록(`ttokttok_pass_order_v1`) → 토스 SDK `payment().requestPayment({orderId, orderName:'똑똑쌤 10회권 · 방문 운동 60분 × 10회', amount:{currency:'KRW', value:900000}, successUrl, failUrl})`.
- `tossReturn86()`이 주문 기록과 `orderId`를 맞춰 회차권 복귀임을 확인 → `tossLiveReturn141(po, …)` → 금액 대조 → `TT_PAY.confirm()` → **DONE 뒤에만** `completePassPayment141()` → 기존 `buyPass(res)` 적립 로직으로 회차권 10회 + 45,000P + 영수증(`method:'토스페이먼츠'`, `orderId`, `amount:900000`) 저장.
- 실패·금액 불일치·504 타임아웃이면 적립 0, `#pass97Result data-state="mismatch|timeout|failed"` + 주문번호 표시(주문 기록 유지 → 재시도 가능). 승인 완료 뒤에는 주문 기록에 `done:true`를 남겨, 같은 성공 URL로 새로고침해도 confirm 재호출·중복 적립 없이 “등록 완료”를 보여 줍니다.
- 시트 문구도 live에서 교체 — “토스페이먼츠로 결제하면 승인 뒤 10회권 10회와 45,000P가 등록돼요.” · “10회권 결제하기 · 900,000원”(데모 계좌이체/상담 후 결제 칩·시연 문구 없음).

### 3-3. `mode: 'test'`(기본) 기존 계약 보존
- `tossKey86()` 기본 = `testClientKey`, `tossMount86`·`pay()`·`tossReturn86()`·`completeBooking()`·`completeGuestBooking86()`·`buyPass()`는 v140과 동일 동작(주문 등록 fetch 없음, 클라이언트 금액 대조, `토스페이먼츠(테스트)`, `tossTest`, 데모 즉시 적립, p4·p8·p12 노출).
- 기존 토스 오류 문구 맵은 `tossPayErr86()` 한 곳으로 모아 중복만 제거(문구·코드 동일, live+`cardReviewNotice`일 때 `REJECT_CARD_COMPANY`에 안내 문구만 덧붙임).

## 4. 국민·현대카드 심사중 안내 · 탈퇴 문구

- 문구 상수 **`TT_PAY_BANK_NOTICE`** 한 곳: “국민·현대카드는 카드사 심사 중으로, 현재 하나·BC·신한·삼성·롯데·농협·우리카드, 계좌이체, 간편결제(카카오·토스·네이버페이)로 결제하실 수 있어요.”
- `ttPayNoticeOn()` = `mode === 'live' && cardReviewNotice === true` 일 때만 표시:
  1. 결제 화면 위젯 아래 `#tossBankNotice` (위젯이 붙을 때)
  2. 무형 상품 고지 카드 `#bookInfoBankNotice141`(결제 수단 줄)
  3. 10회권 시트 `#pass97BankNotice` · 상품 상세 시트 `#productBankRow141`
  4. 카드 거절(`REJECT_CARD_COMPANY`) 오류 문구
- `mode: 'test'` 기본 화면에서는 모두 숨김(숨김 요소는 레이아웃 영향 0 → 캡처 픽셀 차 0).
- `account/delete` `legalRetention` — 탈퇴 시트 `#leaveDesc117`·개인정보 처리방침 요약 ‘보유 기간’에 “결제·취소 기록은 전자상거래법에 따라 5년 보관(마스킹된 주문 기록)” 반영, `ttWipe98`가 서버 응답 `legalRetention`을 보존.

## 5. 실화면 캡처 — `downloads/v141-shot/` 21컷 (3폭 × 7화면) · v140 대비 픽셀 차

Playwright Chromium(DPR 2, 로컬 서버, 외부 서버만 가짜 응답) · `tmp/v139_probe.py` 재사용 · 기본 `mode:'test'`.

| 폭 | 파일 | 넘침/잘림/오류 | v140 → v141 픽셀 차 |
|---|---|---|---|
| 375×812 | `v141_375_01_start`·`02_home`·`03_teachers`·`05~07_book_sheet1~3` | 0 / 0 / 0 | **0.0000%** (0px) |
| | `v141_375_04_mypage.png` | 0 / 0 / 0 | 0.0115% — 푸터 버전 글자 `v140→v141` 영역 `(546,1304)-(558,1321)` |
| 390×844 | `v141_390_01_start`·`02_home`·`03_teachers`·`05~07_book_sheet1~3` | 0 / 0 / 0 | **0.0000%** (0px) |
| | `v141_390_04_mypage.png` | 0 / 0 / 0 | 0.0106% — 푸터 버전 글자 영역 `(561,1304)-(573,1321)` |
| 1280×800 | `v141_1280_01_start`·`02_home`·`03_teachers`·`05~07_book_sheet1~3` | 0 / 0 / 0 | **0.0000%** (0px) |
| | `v141_1280_04_mypage.png` | 0 / 0 / 0 | 0.0034% — 푸터 버전 글자 영역 `(1441,1550)-(1453,1567)` |

- 예약 시트 1/2/3단계 머리 `1 / 3 ×` 순서·중심 오차 `0/0/0px`·닫기 44×44px·간격 10px·머리 높이 그대로(9상태), 3폭 모두 `over 0 · clip 0 · errs []`.
- 실측 원본: `downloads/v141-shot/v141_measure.json`(3폭 × 예약 시트 9상태 + 토큰 487개) · `downloads/v141-shot/v141_pixel_diff.json`(21컷 전후 차).

## 6. 버전·테스트

- 버전 표기 `v140` → `v141`: `meta[name="app-version"]` · 마이페이지 푸터 `#mpVer121` · 설정 시트 `#setVer98`.
- 기존 `tests/app*.test.js` **86파일** `v140`→`v141` 갱신 · `app.v138`·`app.v139`·`app.v140` index.html 바이트 2,823,820 반영 · `app.v140.test.js` A1~A5·B4·E2 정밀 갱신 · `tests/qa_gate.py` JSDOM 목록에 `app.v141.test.js` 추가.
- 신규 **`tests/app.v141.test.js` (73항목)** — 모의 fetch(`/api/pay/order`·`/api/pay/confirm`)·가짜 `TossPayments`로 검증:
  - A(3) 버전 · B(5) CSS 539,761/여유 18,239 · index.html 2,823,820B(≤2,760KiB) · 15px 1,563 · 번호 2/27
  - C(10) 정적 계약 — `TT_PAY_CONFIG` 값·`TT_PAY` 경로·중복 승인 가드·안내문 상수 1곳·`allowedPasses` 필터·10회권 경로·legalRetention·안내 자리 4곳·live 분기에서만 승인·qa_gate/DESIGN
  - D(17) live 회원 결제 — p4·p8·p12 미노출·allowedPassId·라이브 키 위젯·심사중 안내·**이중 클릭 주문 1회**·주문 payload·결제창 요청·초안 유지·**confirm 1회**·DONE 뒤 예약 완료·intakeId/`tossLive`/`tossTest` 없음·영수증·회차권·서버 재전송 0·**confirm 중복 호출 가드(fetch 1회·같은 결과)**·live 키 덮어쓰기 규칙
  - E(4) 클라이언트 금액 불일치(confirm 0·예약 0·mismatch) · 승인 후 다른 금액 재호출 `order_already_used`(fetch 추가 0) · 서버 `amount_mismatch` 400 코드/문구
  - F(5) 504 타임아웃(예약·회차권 0·timeout·안전 안내·주문번호 유지·초안 유지) · 네트워크 오류 `network`
  - G(3) p4 강제 선택 차단(주문 0·blocked) · `REJECT_CARD_COMPANY` 심사중 안내 덧붙임
  - H(8) 10회권 시트 live(결제 버튼·안내·데모 칩 없음) → 주문(p10·900,000·pass) → 토스 결제창 → 주문 기록 저장·승인 전 적립 0 → confirm DONE → 10회·45,000P·영수증·완료 표시 · 새로고침 멱등(confirm 추가 0·중복 적립 0)
  - I(2) 10회권 금액 불일치(confirm 0·적립 0) · 10회권 504 타임아웃(적립 0·timeout·주문번호·주문 기록 유지)
  - J(4) 비회원 guest confirm DONE — 예약 1건·토스페이먼츠·paid·`serverId`·`tossLive.intakeId`·`tossTest` null·완료 화면 서버 접수
  - K(1) `cardReviewNotice=false` — live에서도 안내 숨김
  - L(9) `mode:'test'` 기본 — 테스트 키·p4·p8·p12 노출·주문 fetch 0·클라이언트 대조 완료(confirm 0)·`토스페이먼츠(테스트)`/`tossTest`·10회권 시트 데모 문구·즉시 적립(fetch 0)
  - M(2) 캡처 21컷·`v141_measure.json`·`v141_pixel_diff.json` 존재 · DESIGN-v141.md

## 7. 검증 (최종 빌드 기준)

| 검사 | 결과 |
|---|---|
| jsdom `app.v141.test.js` | **73 통과 / 0 실패** |
| jsdom `app.v140.test.js` · `app.v139.test.js` | **34 · 38 통과 / 0 실패** |
| jsdom `app.v134` · `v135` · `v136` | **66 · 61 · 56 통과 / 0 실패** |
| jsdom `app.v125.test.js` · `app.v86.test.js`(토스 테스트) | **57 · 42 통과 / 0 실패** |
| jsdom `app.test.js` PART 1~4 (node20 · `--max-old-space-size=3400`) | **337 · 310 · 286 · 253 = 1,186 통과 / 0 실패** |
| jsdom 영향권 추가 확인(v32·v48·v53·v59·v60·v93·v97·v104·v112·v116·v117·v118·v128~v133·v137·v138) | **19파일 전부 exit 0 · 0 실패** |
| `format_scan_v51.py --gate` | 화면 37곳 · 글자 노드 1,545개 · **어긋난 표기 0건** |
| `contrast_v45.py` 4폭(375·768·1024·1280) | 4폭 모두 **본문 대비 위반 0건 · UI 경계 <3:1 0건** |
| Chromium E2E `base,v17,v18` | **461 통과 / 0 실패** |
| 실화면 캡처 21컷(375·390·1280 × 7화면) | 넘침 0 · 잘림 0 · JS 오류 0 · v140 대비 18컷 0.0000%(내 정보는 푸터 버전 글자만) |

## 8. 남은 확인 사항 (대표님 결정·승인 대기)

1. **오픈 상품 범위** — `1회권 + 10회권`(현재 코드 기본값 `allowedPasses: ['p1','p10']`) vs `1회권만` 결정. 1회권만이면 `allowedPasses`에서 `'p10'`을 빼면 10회권 실결제가 차단됩니다(이미 10회권 시트는 live에서 `p10` 주문만 타므로 함께 막히도록 필요 시 한 줄).
2. **토스 라이브 시크릿 키** — vault `TT_TOSS_SECRET_KEY` 미등록(현재 3개 named secret 뿐). 등록 후 `.env` 주입·`PAY_ENABLED=1`·relay v2.6 배포·`/health` 확인.
3. **알림톡** — 잔액 0원·`dry_run`, 발신번호/실발송 전환·충전은 대표 승인(돈). 비회원 경로는 문자 호출 없음(기존과 동일).
4. **실카드 1건 스모크(대표 승인)** — 90,000원 결제→당일 전액 취소. `gh-pages` 배포(v116 → v141 승인) 후 진행.
5. **국민·현대카드 심사 완료 시** — `cardReviewNotice: false`로 안내 4곳을 한 번에 끔(문구 상수는 그대로).
6. **`gh-pages`** — 라이브 v116(`4aa294d`) 그대로. 배포는 별도 승인 후(백업→index.html 교체→md5 확인).

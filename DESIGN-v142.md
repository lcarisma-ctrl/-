# DESIGN-v142 — 라이브 QA(2026-12-20) P0 3건 + P1 결함 일괄 수정

기준: `v141` (`main` `bd3e5e9`, 라이브 `gh-pages` `0441975`) → **`v142`**.
QA 원문: `work/ttokttok-launch/LIVE-QA-REPORT-2026-12-20.md`

## 1. P0-1 토스 결제위젯 `INVALID_VARIANT_KEY` 복구
- **원인**: 예약 3/3 `1회권(90,000원)`이 위젯(PaymentWidget) 경로 — 상점에 결제위젯 상품이 없어
  `payment-widget/…?variantKey=DEFAULT` 404. `#tossError`가 hidden 인 `#tossPayCard` 안에 있어 오류가 보이지도 않았다.
- **수정**:
  - live 결제는 상품(10회권)과 같은 **토스 결제창** `TossPayments(key).payment({ customerKey: TP.ANONYMOUS }).requestPayment({ orderId, orderName, successUrl/failUrl, amount:{currency:'KRW',value:amt}, customerName, customerMobilePhone })` 로 통일.
  - `tossMount86` live 분기: `T86.phase='ready'`, `T86.widgets=null`(위젯 호출 0), `#tossBadge86`(테스트 결제) 숨김, `#tossSub86` 문구 교체, `#tossPayNote` = **"토스페이먼츠로 안전하게 결제돼요."**, 국민·현대 안내(카드심사) 노출, `#f-pays` 숨김.
  - **`#tossError`·`#tossRetry`를 `#tossPayCard` 밖으로** 이동 — SDK 로드·결제창 호출 실패(SDK_*) 시 `tossShowErr86` 이 화면에 보인다.
  - `tossReady()` live 허용, `state().mode` = `'payment' | 'widget'`. live 주문 실패 분기: `SDK_*` → "결제 모듈을 불러오지 못했어요. 인터넷 연결을 확인하고 다시 시도해 주세요." + `tossShowErr86` + 결과 상자 `order_failed`.
  - test 모드 위젯 경로(테스트 키·`setAmount`·클라이언트 대조)는 그대로 보존.

## 2. P0-2 둘러보기(비가입) 예약 탭 시드 제거
- `bcalOn(iso)` · `bcalNextBooking()` 이 `role === 'guest'` 이면 빈 결과. (시드 예약 `박서준` · `TT-261021-7302` · 12/22 점 숨김, 빈 날 안내)
- 로그인 고객의 시드 예약 표시는 그대로(가드 guest 한정).

## 3. P0-3 지역 확인 시트 "N명 활동중" ↔ 목록 불일치
- `teachersInProvince(province)` 가 `teachers`(시연 14명 포함) 대신 **`patientTeachers()`(실계정 필터 후)** 를 사용.
- 공개 live: 활동 지역 1곳(경기) · `선생님 1명 활동중` · 토스트 `경기 선생님 1명을 보여드려요.` ↔ 목록 1명. 서울은 `모집 중`. (devtools 시연은 기존 14명 유지)

## 4. P1
- **NaN**: `'… 지급합니다. ' + +` 의 단독 `+` 제거 → `환자 결제액은 어느 등급이든 90,000원으로 같고`.
- **정산 표 잘림(390px 33px)**: `gradeTable()` 을 `<div style="overflow-x:auto;-webkit-overflow-scrolling:touch">` 로 감쌈(인라인 — **CSS 539,761자 무변경**). 래퍼 client 324 / scroll 390, 문서 가로 넘침 0.
- **live 미판매 4·8·12회권 문구**: `livePassList142()`(allowedPasses p1·p10) 로 요금표·서비스·환불 `비용 안내`(함수 항목)·FAQ Q6(`faqAnswerOf`)를 live 1·10회권만으로 표시. test 모드는 종전 그대로.
- **TT_BLOCK141**: `실결제 기간에는 1회권(90,000원)과 10회권(900,000원)만 결제할 수 있어요.`
- **로그인**: 첫 방문 `다시 오셨네요` → **똑똑쌤 시작하기**(`isReturning142()` — 가입·저장 계정·기존 부팅 계정으로 재방문 구분), 첫 방문 `#gateTip` 무료 평가 안내. `#suPhone` 입력 시 빨간 오류 즉시 해제(aria-invalid false·is-error 제거·`#suPhoneErr` 비움). 카카오 역할 오타 **`고객으로 시작`**. (카카오 뒤 휴대폰 본인확인 생략 여부는 현 흐름 유지)
- **실가입 신규 계정 시드 0**: `realSignup134()` 기준 `cardStore`(신한카드 **** 4821·카카오페이) · `readCs87`(상담 내역 2건) · `loadCallbackStore`(CB-261220-01) 가 빈 상태로 시작. `ttFinishLogin` 신규 가입 초기화에 카드·상담·콜백 비움 추가.
- **live 개발·시연 문구**: g92 `예시 프로필 · 시연용` 은 `isDemoProfile(t)` 일 때만 · 신뢰 배지 문구 `후기와 신뢰 배지는 실제 방문·후기 기록을 바탕으로 계산해요.` · 고객센터 1:1 상담 안내/시스템 말풍선의 "실제 문자·알림톡은 보내지 않아요" 를 live 에서 운영 안내로 교체.
- **예약 초안 보존**: `closeBookFlow101` 에서 작성 중이면 저장. `startBooking` 이 `passId` p1/eval 호출(예약 탭 CTA·둘러보기·홈)에서 저장 초안(`applyBookingDraft`) 또는 메모리 진행분을 되살림. 홈 신청(`#homeBookBtn`·가이드·요약)은 `fresh142` 로 새로 시작. 결제 완료 시 초안 비움(기존) · 완료 화면 뒤 홈으로 가면 1단계 초기화.

## 5. 예산·검증
- `index.html` **2,825,296 bytes** (2,760KiB 2,826,240 이하 · 여유 944B)
- CSS **539,761자** (무변경) · 중괄호 5,733/5,733 · `@media` 179 · `font-size:` 1,563
- 고객센터 번호 010-9218-8577 2회 / 031-919-8577 27회(26줄) 그대로 · `live_gsk_`/`live_sk_` 0건 · `live_gck_` 1건
- 옛 내부 문서 주석 3곳(v13·v16·v79)을 한 줄로 압축해 상한 안에 넣음(동작·문구 무변경)
- 테스트: **`tests/app.v142.test.js` 신규(56항목)** · `app.v141.test.js` 73항목(위젯→결제창 계약 갱신, test 모드 주입 유지) · 기존 스위트 버전·예산·live 목록 계약 갱신 · `qa_gate.py` 에 v142 등록
- 캡처: `downloads/v142-shot/` 7컷(390×844) + `v142_measure.json`
  - `v142_390_01_rules.png` 요금·이용 규칙(NaN 제거·정산 표 스크롤 래퍼)
  - `v142_390_02_guest_booking.png` 둘러보기 예약 탭 빈 상태
  - `v142_390_03_region_sheet.png` 지역 시트(서울 모집 중) · `v142_390_04_region_teachers.png` 경기 1명 목록+토스트
  - `v142_390_05_book_step3_p1.png` 예약 3/3 1회권(결제창 안내·결제 버튼, 테스트 배지 없음)
  - `v142_390_06_kakao_role.png` 카카오 역할(고객으로 시작) · `v142_390_07_login_first.png` 첫 방문 로그인
- 롤백 기준: `gh-pages` `0441975` (v141 라이브)

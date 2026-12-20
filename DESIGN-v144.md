# DESIGN-v144 — 뮤즈 P0 5건 일괄 수정 (레이어 겹침 · 예약 데이터 · 게스트 세션 · 상담 문의 · 선생님 로그인)

기준: `v143` (`main` `bd8f3e6`, 라이브 `gh-pages` `7175cc8` = v142) → **`v144`** (`main`만 커밋·푸시, `gh-pages` 무수정).
보고 원문: 공용 협업 대화방 `id: 122` — 뮤즈가 라이브 `v142`를 직접 눌러 검증한 P0 5건 (2026-12-20 21:19:51).
재현: `v143` 실화면(Chromium/Playwright 390·375·1280)에서 5건 모두 재현 → 원인 확정 후 수정 (`tmp/v144_repro.py`·`tmp/v144_repro2.py`).

## 1. P0 5건 — 원인 → 수정 → 실측

### P0-1 레이어 겹침 (검은 토스트가 날짜 칩을 덮음 · 시트 헤더가 본문 제목을 반가림 · 검은 금액 바가 행을 가림)
- **원인(재현 확정)**
  - `#toast` 가 `position:fixed; bottom:88px`(3단계 `body.show-book-total` 이면 `bottom:166px`) 고정 — 예약 시트(390에서 y236~844) 본문 위에 떠서 **날짜 칩·본문 아래 줄을 실제로 덮었다**(`tmp/v144_repro/08_book_step1_scrolled.png`). `body.sheet-open .toast{top:14px}` 규칙은 있었지만 예약 시트는 `sheet-open` 을 켜지 않고 `body.bookflow101` 만 켠다(그래서 안 걸렸다).
  - `.bsheet101-head` 는 `position:relative` 로 흐름 안(본문과 겹침 0px)이지만, 본문을 스크롤하면 내용이 머리 경계에서 **글자 중간이 칼같이 잘려** 반가림처럼 보였다(경계 처리 없음). 본문 `padding-bottom` 14px · `scroll-padding-top` 없음.
  - `#bookTotalBar` 는 v111부터 시트 안 자기 줄(본문과 `#bookFoot103` 사이, `position:static`) — **진짜 겹침은 0px**였고, "금액 바가 행을 가린다"는 관찰은 토스트(검은 바)가 본문 아래 줄 위에 뜬 것과 합쳐진 현상. 다만 본문↔합계 바 간격이 0~4px 로 빡빡해 마지막 줄이 붙어 보였다.
- **수정**
  - CSS: `body.bookflow101:not(.sheet-open) .toast{top:max(8px,calc((100vh - max(72vh,520px) - 44px) / 2));bottom:auto;transform:translate(-50%,-6px)}` + `.is-on{transform:translate(-50%,0)}` — 예약 시트가 열려 있고 다른 시트(동의서 등)가 없을 때 토스트를 **시트 위 배경(스크림) 영역** 가운데로 올린다. 동의서 시트가 열리면 기존 `body.sheet-open .toast{top:14px}` 가 그대로 적용된다.
  - CSS: `#bookSheet101 .bsheet101-body{scroll-padding-top:12px;padding-bottom:28px}` · `.is-scrolled101{-webkit-mask-image:linear-gradient(180deg,transparent 0,#000 14px);mask-image:…}` · `#bookSheet101 .book-total{margin-top:10px}`.
  - JS: `bindSheetHeadShadow122` 의 `sync()` 가 머리(`head.is-scrolled101`)와 함께 본문(`body.is-scrolled101`)에도 스크롤 클래스를 토글 — 본문이 스크롤된 동안 머리 아래 14px 은 옅게 페이드되어 "잘린 글자"가 사라진다.
- **실측(`downloads/v144-shot/v144_measure.json` → `checks.p01_layers`)**
  - 6개 상태(1단계 열림 · 1단계 토스트 · 3단계 상단 · 3단계 토스트 · 3단계 스크롤380 · 3단계 바닥) × 3폭(375·390·1280)에서
    `head_body / toast_head / toast_body / toast_total / toast_foot / toast_chips / total_body / foot_body / total_foot` **전부 0px² — 가림·겹침 0**.
  - 간격: 머리↔본문 0px(경계 일치) · 본문↔합계 바 **10px** · 합계 바↔발 **6px** · 토스트↔시트 머리 **99~124px**(390)·**55px**(375)·**93~118px**(1280).
  - 토스트는 1단계·3단계 모두 실제로 떠 있는 상태(`toastOn_step1/toastOn_step3: true`)에서 측정. 스크롤 시 `scrolledClass_step3: true`.
  - 캡처: `v144_390_11_p01_step1_toast.png` · `v144_390_13_p01_step3_toast.png` · `v144_390_14_p01_step3_scrolled.png` · `v144_375_01_p01_step1_toast.png` · `v144_1280_02_p01_step1_toast.png` · `v144_1280_04_p01_step3_scrolled.png`.

### P0-2 예약 데이터 불일치 (방문 지역 `-` · 하지 않은 동의에 완료일 · 결제 버튼 중복)
- **원인(재현 확정)**
  - **방문 지역 `-`**: 주소 입력 핸들러는 `bk.address` 만 저장했고, 다음 주소검색 `oncomplete` 도 `#bookAddress` 값 + input 이벤트만 발행 — `#bookProvince/#bookDistrict`(v101부터 숨김)는 채워지지 않았다. 요약은 `bk.province ? … : '-'` 이라 주소를 넣어도 `-`.
  - **미동의 완료일**: 둘러보기(게스트)가 시연 계정(seed `usr-demo`)을 그대로 쓰고, seed 동의 기록 `consent-demo-1`(`agreedAt 2026-10-21T01:30:00Z`)을 `consentsOf()` 가 돌려줬다 → 동의 카드가 `동의 완료 | 2026.10.21 (수) 10:30`, 시트 체크박스 3개 체크 상태. 또 `consentStamp(c)` 가 `agreedAt` 이 없으면 **오늘/지금 시각(`todayIsoKst()`/`nowHM()`)으로 지어내는** 폴백이 있었다.
  - **결제 버튼 중복**: v121에서 하단 고정 바에 `#bookPayFoot103` 을 추가하면서 본문 `#payBtn` 을 숨기지 않아 3단계에 같은 결제 버튼 두 개(본문 + 하단 바)가 보였다.
- **수정**
  - `parseAddrRegion144(text)` / `applyAddrRegion144(text)` 신설 — 17개 시·도 접두(서울특별시·경기도… → 짧은 키) → `REGIONS` 사전으로 시군구 대조(공백 포함 '고양시 일산동구' 등) → 없으면 `시/군/구` 정규식(시+구 결합 포함). 시·도 없이 동 이름만 적으면 **이미 고른 시·도 안에서 먼저** 찾고, 없으면 사전에서 유일한 시·도를 찾는다. 못 찾으면 기존 선택을 **지우지 않는다**.
    - `#bookAddress` input 핸들러 → `applyAddrRegion144` → 숨은 셀렉트에 값 설정 + `change` 디스패치(`bk.province/district` 갱신) · `bk.addrRegion144` 저장.
    - 주소검색(Daum) `oncomplete` 는 원래대로 input 이벤트를 발행하므로 같은 경로를 탄다.
    - `renderSummary()` 방문 지역 행 = `regionLabel144()`(셀렉트 값 우선, 비면 `bk.addrRegion144` → '-').
    - 초안(`bookingSnapshot`/`applyBookingDraft`/`resetWizard`)에 `addrRegion144` 포함.
  - 동의: 게스트 전용 기억 `guestConsents144` 신설 — `consentsOf()` 는 `role === 'guest'` 이면 이것만 돌려준다(시연 계정 `consent-demo-1` 상속 0). `saveConsentRecord` 는 게스트일 때 `saveAccount()` 없이 이 배열에만 쌓는다(`userId: 'usr-guest'`). `enterGuest()` 마다 초기화.
  - `consentStamp(c)` 는 `agreedAt` 이 없으면 **빈 문자열** — 지어내는 폴백 제거. 카드·시트·완료 요약은 시각이 있을 때만 날짜를 붙인다(동의 전: 칩 `미작성` · `필수 3항목이 남았어요` · 체크박스 0).
  - 결제 버튼: CSS `body:not(.is-test) #wstep-3 #payBtn{display:none}` — 실사용 화면의 3단계 결제 버튼은 **하단 고정 바 `#bookPayFoot103` 하나**. `#payBtn` 노드·문구 동기화(`syncFootPay121`)·클릭 위임(`if (!real || real.disabled) return; real.click();`) 은 그대로 두어 토스 결제창 호출 경로를 바꾸지 않았다. 시연 테스트 콘솔(`?test=1`, `body.is-test`)에서는 기존 본문 버튼 유지. 토스 **결제위젯**(시연·테스트 폴백)이 붙어 결제 버튼 바로 위 안내(`#tossHint112`)가 보일 때만 `tossHint112(true)` 가 본문 `#payBtn` 을 `inline-flex` 로 함께 보인다 — 실사용(live 결제창)에서는 안내가 숨으므로 3단계 버튼은 하단 바 하나뿐이다.
  - `startGuestBook93`/`gateProductLink94`: 비로그인 첫 방문은 반드시 `enterGuest()` — 상품 페이지·비회원 예약이 시연 고객 계정으로 흘러가지 않는다.
- **실측(375·390·1280 동일)**
  - 주소 `경기도 파주시 와석순환로515번길 10, 111동 4603호` 입력 → 요약 **방문 지역 `경기 파주시`**(`summary_region_step3`) · 주소 줄 `경기 파주시 · …` · 지역 줄 `경기·파주시`.
  - 동의 전: 칩 `미작성` · 체크 0 · `satisfied().stamp: ""` · 상태 `필수 3항목이 남았어요 · …` (완료일 0).
  - 필수 3 체크 후 저장: 칩 `동의 완료` · `2026.12.20 (일) 05:02 동의 · 문서 consent.v1 …`(실제 체크 시점) · `satisfied().ok: true`.
  - 결제 버튼: `payBtnVis: false` · `payFootVis: true` · 둘 다 문구 `토스로 결제하고 예약 완료`.
  - 캡처: `v144_390_10_p02_addr_region.png` · `v144_390_12_p02_step3_top_single_pay.png` · `v144_390_16_p02_consent_unagreed.png` · `v144_390_17_p02_consent_agreed.png` · `v144_1280_03_p02_step3_top.png`.

### P0-3 게스트 → 선생님 지원 → 뒤로가기 세션 버그
- **원인(재현 확정)**: 부팅 기본 `role='customer'`(가입 기록 없음). `#gateTeacherLink` 핸들러가 `setRole('therapist')` 를 불렀고 → `teacherAuthorized()` false → 토스트 후 **`'customer'`(시연 계정)로 폴백**. `openPartner` 는 `lastPartnerFrom='mypage'` 를 잡아 `[data-partner-back]` 이 **데모 계정 내 정보(`screen-mypage`)** 로 이동했다(`tmp/v144_repro/04_teacher_back.png`).
- **수정**
  - `#gateTeacherLink`: `setRole('therapist')` 제거. 게이트에서 진입했으면 `enterGuest()`(게스트) 후 `partnerFrom144='gate'`, `openPartner('apply')`. `ROLE_DEF.guest.screens` 에 `'partner'`·`'cs'` 추가.
  - `openPartner` 가 `partnerFrom144` → `partnerOrigin144`(`gate`/`guest`/`mypage`/`tp-mypage`)를 기록. `[data-partner-back]` 은 `gate` 면 `showTab('home')` + `openGate()`(첫 화면 복귀), `guest` 면 게스트 홈.
  - `setRole`: 비인가 `therapist`/`admin` 폴백을 `readSignup() ? 'customer' : 'guest'` 로 — 비로그인은 절대 시연 고객으로 가지 않는다.
  - `gateProductLink94`·`startGuestBook93`: 비로그인은 `enterGuest()` 강제.
- **실측**: 첫 화면(비로그인) → `선생님 지원` → `screen-partner` · `role: guest` · `body.mode-guest` · 가입 기록 null · 화면에 `현수 고객` 0 → `[data-partner-back]` → `entryGate` 열림 · `screen-home`(게스트 홈) · `role: guest` · `screen-mypage` 비활성.
  - 캡처: `v144_390_05_p03_partner_guest.png` · `v144_390_06_p03_back_gate.png`.

### P0-4 게스트 첫 화면 상담·문의 동선
- **원인(재현 확정)**: `#g94QuickChat` 핸들러가 `openGateSheet('signup')` — 로그인 시트(`똑똑쌤 시작하기`)가 떴다.
- **수정**: `#g94QuickChat` → 게이트를 닫고 비로그인은 `enterGuest()` 후 `csFromGate144=true` · 뒤로가기 라벨 `돌아가기` · `showTab('cs')`(고객센터 `#screen-cs101`). 고객센터에는 카톡 빠른 상담(`pf.kakao.com` 링크)·전화 상담(`031-919-8577`·평일 09:00~18:00)·1:1 상담·불만·환불·FAQ(`[data-mp-faq]` → `#faqSheet`) 가 그대로 있고 모두 로그인 없이 열린다. `#csBack101` 은 `csFromGate144` 면 `showTab('home')` + `openGate()`, 아니면 기존 `mypage`. 내 정보에서 고객센터를 열 때는 라벨 `내 정보` 로 원복.
- **실측**: click `상담·문의` → `screen-cs101` active · `role: guest` · 로그인 시트 미오픈 · `cs_has`: kakao/phone/hours/faq/inquiry 모두 true · `[data-mp-faq]` → `faqSheet is-open: true` · `#csBack101` → `entryGate` 열림 · `screen-home` · `csBackLabel: 내 정보`.
  - 캡처: `v144_390_02_p04_guest_cs.png` · `v144_390_03_p04_guest_faq.png` · `v144_390_04_p04_back_gate.png`.

### P0-5 기존 선생님 로그인 진입 추가
- **원인(재현 확정)**: 첫 화면에는 `로그인`(고객 가입·로그인 시트) · `둘러보기` · `선생님 지원` 만 있었다. 선생님 의도로 로그인하는 경로가 없어, 기존 선생님이 일반 로그인을 쓰면 고객(`customer`)으로 가입·이동했다.
- **수정**
  - 첫 화면 조용한 링크 줄에 `선생님 로그인`(`#gateTeacherLogin144`) 추가(지원 링크 앞). 좁은 화면에서 넘치지 않게 `#entryGate .g68-quiet{flex-wrap:wrap;row-gap:0}`.
  - 로그인 시트 `gateSheetIntent('teacher')` 신설 — 제목 `선생님 로그인`, 안내 `등록한 휴대폰 번호나 카카오로 선생님 화면에 로그인하세요.`, 팁 `선생님 계정으로 로그인하면 방문 요청·일정·정산을 볼 수 있어요`, 휴대폰 안내 문구 선생님용, 단계 표시(1/3) 숨김.
  - 시트 1단계에 전환 링크 `#suSwitch144` — `선생님이신가요? 선생님 로그인` ↔ `고객이신가요? 고객으로 로그인`(상대 의도로 바로 전환).
  - `suStart()`: `SU_INTENT==='teacher'` 면 `rk98='therapist'`. `kakaoAfterProfile98`: 선생님 의도면 역할 선택을 건너뛰고 `kakaoPickRole98('therapist')`. `ttAfterVerify`: `roleForLogin144(row)` — 선생님 의도에서 기존 계정이 `customer` 여도 **승인된 지원서(partner) 번호와 같으면** `therapist` 로 승격.
- **실측**: 첫 화면 `suSwitch: 선생님이신가요? 선생님 로그인` → click → 시트 `선생님 로그인` · `고객이신가요? 고객으로 로그인` → 전환 링크 → `똑똑쌤 시작하기`. jsdom: 선생님 의도 OTP 신규 → `role therapist` · `signup.role therapist` · `screen-tp-home` · 게이트 닫힘. 기존 선생님(로컬 사용자 행) → 3단계 없이 `tp-home` · 행 재생성 0. 고객 로그인 경로는 그대로 `customer`·`screen-home`.
  - 캡처: `v144_390_01_gate.png` · `v144_390_07_p05_teacher_login.png` · `v144_390_08_p05_switch_customer.png`.

## 2. 함께 정리한 것 (예산)
- `index.html` 바이트 예산(2,760KiB = 2,826,240B)이 v143 기준 **751B 여유**뿐이라, v144 코드(+약 10KB)를 위해 **HTML 주석 277개(31,628B)를 정리**(v64 로그인 표식 1개·`토스페이먼츠 결제 링크` 문구 1개는 유지). DOM·문구·동작 영향 0.
- 결과: `index.html` **2,804,841 bytes** (상한 2,826,240 · **여유 21,399B**).
- CSS **540,469자** (v143 539,761 + v144 규칙 708자) · 상한 558,000 · **여유 17,531** · 중괄호 5,741/5,741 · `@media` 179 · `font-size:` 1,563 (15px 상향 미적용).
- 고객센터 번호: 010-9218-8577 **2회** / 031-919-8577 **27회(26줄)** 그대로 · `live_gsk_`/`live_sk_` 0건 · `live_gck_` 1건 · 실결제·실문자 0건.

## 3. 검증
- **`tests/app.v144.test.js` 신규** — P0 5건 계약(정적 규칙 + jsdom 실동작 + `v144_measure.json` 실측) · 버전·예산 · 문서/캡처 확인.
- 기존 스위트: 버전 `v144` · 예산 리터럴(540,469 / 17,531 / 5,741 / 2,804,841) 갱신, v86 게스트 화면 목록·v127 고객센터 카드 핸들러 정규식 갱신, `qa_gate.py` 에 `app.v144.test.js` 등록.
- **실화면 캡처**: `downloads/v144-shot/` 25컷 + `v144_measure.json` (`ok: true`, `errors: []`, 외부 요청 0 · 가짜 OTP/토스 응답만 사용).
  - 390: `01_gate` · `02_p04_guest_cs` · `03_p04_guest_faq` · `04_p04_back_gate` · `05_p03_partner_guest` · `06_p03_back_gate` · `07_p05_teacher_login` · `08_p05_switch_customer` · `09_p01_step1_open` · `10_p02_addr_region` · `11_p01_step1_toast` · `12_p02_step3_top_single_pay` · `13_p01_step3_toast` · `14_p01_step3_scrolled` · `15_p02_step3_bottom` · `16_p02_consent_unagreed` · `17_p02_consent_agreed`
  - 375: `01_p01_step1_toast` · `02_p01_step3_toast`
  - 1280: `01_p01_step1_open` · `02_p01_step1_toast` · `03_p02_step3_top` · `04_p01_step3_scrolled` · `05_p02_consent_unagreed` · `06_p02_consent_agreed`
- 롤백 기준: `gh-pages` `7175cc8` (v142 라이브 — 이번 작업으로 바뀌지 않음).

# 똑똑쌤 v135 — 신규 가입 알림·쿠폰 시연 저장소 분리 + 잔여 시연 노출 차단 (2026-12-20)

> v134(`main` `48eb281`)에 이어 `main` 브랜치에서만 작업·커밋했습니다.
> **`gh-pages`(라이브 v116, `4aa294d`)는 수정·푸시하지 않았습니다** — 토스페이먼츠 카드사 심사(`SB_glcariprv4`)가 끝날 때까지 라이브는 v116 그대로입니다.
> 가격(회당 90,000원 VAT 포함 · 첫 방문 평가 무료 · 10회권 900,000원 · 보호자 5% 45,000P)·수수료·환불 정책(24시간 전 100% / 이내 50%)·
> `dry_run`·단일 파일 구조(`src/app.template.html` → `index.html`)·결제 3단계 기본 선택 `첫 방문 평가 무료(0원)`·v128 토스 블루(`#3182F6` / `#1B64DA`) 토큰·
> v129 PC 헤더 `64px` 고정(`scrollbar-gutter:stable`)·v131 선생님 1명 필터(`.is-solo131`)·11px 글자 바닥·v132 375×812 시작 화면 수납·
> v133 선생님 카드 `첫 빈자리` 정렬(`#teacherList .t94c .t-trust90>.t90-i:last-child{align-items:flex-start;text-align:left}`)·v134 빈 계정 초기화(`freshAccount()`)는 그대로입니다.
> 고객센터 번호(`010-9218-8577` / `031-919-8577`)도 미변경. `수케어` 표기 없음 · '선생님 비교하기' 미추가 유지.
> **CSS 는 한 글자도 늘지 않았습니다** — v134 와 같은 **537,021자**(상한 558,000, 여유 **20,979자**) · `@media` 178 · 중괄호 5,731/5,731.
> CSS 주석 한 곳만 같은 길이로 표기 정리(`scrollbar-gutter:stable` → `scrollbar-gutter stable`)해 v129 C3(선언 1개)가 통과합니다.

## 0. 왜 했나 (요약)

v134 §9-2 에 남긴 **기기 공용 시연 저장소 3가지**를 마감했습니다. 실제 신규 고객이 `__TT_DEVTOOLS__` 없이 **시작하기 → 휴대폰 문자 인증 → 이름 입력 → 전체 동의하고 시작**으로 가입해도,

1. 홈 우측 상단 알림 벨에 파란 점·배지 **"6"** 과 시연 알림 6건(`seedNotifs` 4장 + 시연 파트너 일정에서 만든 4주 재평가 고객 알림 2건),
2. 내 정보/쿠폰함에 시연 쿠폰 **2장**(`couponStore` 시드 `cp-eval`·`cp-10000`),

이 그대로 남아 있었습니다. 이번 판에서 **`realSignup134()`(실제 신규 가입 완료) 경로에서만** 알림·쿠폰 저장소를 빈 상태로 분리하고, 새로고침(재부팅) 뒤에도 시드가 다시 심기지 않게 막았습니다. `seedNotifs()`·`seedCoupons()`·`seedAccount()` 시드 자체와 `?auth=demo`·`__TT_DEVTOOLS__` 검증 계약은 그대로입니다.

## 1. 원인

1. **알림 6건의 구성** — 부팅 때 `notifStore` 는 `seedNotifs()` 4장(`nt-visit`·`nt-d1`·`nt-report`·`nt-coupon`)으로 채워지고, 이어 `syncReevalNotifs()` 가 시연 파트너 일정(`partner.schedule`·`sharedJournals`)에서 고객 알림 `ntf-reeval-c-2026-12-23`·`ntf-reeval-c-2026-12-20` 2장을 더해 **고객 미읽음 6건**이 됐습니다(선생님 알림 4주 재평가 2건은 `audience:'teacher'` 라 배지 계산에서 제외). 부팅 중 `syncReevalNotifs()` 가 `saveJson(NOTIF_KEY, notifStore)` 로 저장소에까지 저장해 두었습니다.
2. **쿠폰 2장** — `couponStore` 는 `readJson(COUPON_KEY)` 가 배열이 아니면 `seedCoupons()` 2장을 그대로 메모리에 올렸습니다. 가입해도 이 배열은 손대지 않았습니다.
3. **v134 는 계정·화면만 초기화** — `freshAfterSignup134` 블록은 `account = freshAccount()` 로 계정만 바꾸고 `notifStore`·`couponStore` 는 건드리지 않았고, `realSignup134()` 도 계정 밖 시연 환자(일지·평가지·목표·차트)에만 쓰였습니다.
4. **재부팅 시 재시드** — `notifStore` 초기화는 `saved` 가 비었으면 `seedNotifs()` 로 되돌리고, `couponStore` 초기화는 배열이 아니면 `seedCoupons()` 로 되돌립니다. 빈 저장소(`[]`)를 저장해 두어도 이 폴백을 막지 않으면 새로고침 뒤 시드가 되살아납니다.
5. **v129 C3(기존 실패 1건)** — `scrollbar-gutter:stable` 문자열이 2번 세어졌는데, 한 번은 선언(`.app{scrollbar-gutter:stable}`)이 아니라 바로 앞 CSS 주석 `/* v129 · PC 헤더 64px 고정 · scrollbar-gutter:stable */` 안의 같은 글자였습니다. 중복 선언이 아니었습니다.

## 2. 분리 설계 — `realSignup134()` 경로에서만 시연 저장소를 뺀다

`realSignup134()`(개발 도구가 아니고 `ttokttok_real_signup_v1='1'`)를 기준으로 `notifStore`·`couponStore` 초기화와 `syncReevalNotifs()` 를 분기했습니다.

```js
/* v135 · 시연 알림 시드(seedNotifs 4장)의 id — 실제 신규 가입 고객의 알림함에서는 뺀다. */
function seedNotifId135(id) { ... 'nt-visit' | 'nt-d1' | 'nt-report' | 'nt-coupon' ... }

var notifStore = (function () {
  var saved = readJson(NOTIF_KEY);
  var real135 = false;
  try { real135 = realSignup134(); } catch (eNr135) {}
  if (real135) {
    /* 시연 알림으로 채우지 않고 빈 알림함(0건)으로 시작한다. 새로고침 뒤에도 그대로. */
    return (Array.isArray(saved) ? saved : []).filter(function (n) {
      return n && n.id && n.title && !seedNotifId135(n.id);
    }).map(function (n) { return TtModel.normalizeNotification(n); });
  }
  if (!Array.isArray(saved) || !saved.length) saved = seedNotifs();
  ... /* 기존 그대로 */
})();

var couponStore = (function () {
  var real135 = false;
  try { real135 = realSignup134(); } catch (eCp135) {}
  var saved = readJson(COUPON_KEY);
  if (!Array.isArray(saved)) saved = real135 ? [] : seedCoupons();
  if (real135) saved = saved.filter(function (c) { return !(c && (c.id === 'cp-eval' || c.id === 'cp-10000')); });
  ... /* 기존 그대로 */
})();

function syncReevalNotifs() {
  var real135 = false;
  try { real135 = realSignup134(); } catch (eR135) {}
  var alerts = real135 ? customerReevalAlerts() : teacherReevalAlerts();   /* 실제 신규 가입은 고객 자신의 기록만 */
  ...
  if (!real135 && notiAllowed118('remind') && ...) { ... 선생님 4주 재평가 알림 ... }
  ...
}

/* ttFinishLogin — freshAfterSignup134 블록 (v134 C3 계약 뒤) */
saveAccount();
try { notifStore.length = 0; saveJson(NOTIF_KEY, notifStore); } catch (eNt135) {}
try { couponStore.length = 0; saveJson(COUPON_KEY, couponStore); } catch (eCp135b) {}
try { renderNotifs(); } catch (eRn135) {}
try { renderCoupons(); } catch (eRc135) {}
```

| 경우 | `realSignup134()` | 결과 |
|---|---:|---|
| **실제 신규 가입 완료** (문자 인증 → 이름 → 시작, `__TT_DEVTOOLS__` 없음, `freshAfterSignup134`) | 완료 직후 참 | `notifStore=[]`·`couponStore=[]` 저장 → 알림 0건·벨 배지 숨김·쿠폰 0장 |
| **실제 신규 가입 기기의 새로고침** | 참 | 저장된 `[]` 그대로 — 시드 재생성 없음 · `syncReevalNotifs` 는 `customerReevalAlerts()`(0건) |
| 첫 방문(가입 전, 시드 부팅) | 거짓 | 기존 계약 그대로(`seedNotifs` 4장 + 재평가 2건 · 배지 6 · 쿠폰 2장) |
| `?auth=demo` · `__TT_DEVTOOLS__` 검증 모드 | 거짓 | 기존 그대로(시드 계정·알림 4장·쿠폰 2장) |
| `?fresh=1` 시연 모드 | 거짓 | 계정만 빈 계정, 알림·쿠폰 시드는 기존 그대로 |
| 기존 회원(`existing=true`) · 저장 계정이 있던 기기 · `existing=false` 지만 `freshAfterSignup134` 아님 | 거짓(또는 플래그 없음) | 기존 계약 그대로 |

- **알림 초기화 + 빈 상태 저장** — 가입 완료 블록에서 `notifStore.length = 0`·`couponStore.length = 0` 후 `saveJson(NOTIF_KEY/COUPON_KEY, [])` 로 저장소까지 `[]` 로 맞춥니다. 새로고침 때 `realSignup134()` 가 참이면 `seedNotifs()`·`seedCoupons()` 폴백을 타지 않으므로 빈 상태가 유지됩니다.
- **시연 재평가 알림 차단** — `syncReevalNotifs()` 는 본래 `teacherReevalAlerts()`(시연 파트너 일정·시연 일지)로 고객 알림까지 만듭니다. 실제 신규 가입 고객에게는 이 시연 데이터가 보이면 안 되므로, `realSignup134()` 일 때는 `customerReevalAlerts()`(고객 자신의 예약·회차·일지만)를 씁니다. 새 고객은 기록이 0이라 알림도 0이고, 가입 직후 `renderJournalV20()` 이 다시 불려도 시연 재평가 알림이 되살아나지 않습니다.
- **분류 칩 숨김** — `renderNotifs()` 에서 고객 알림이 0건이면 `#notifChips` 도 `hidden` 으로 감춥니다(시연 데모처럼 알림이 있으면 그대로 4개). 알림함을 열면 v129 `[상시 안내](#notifPin129)` + 빈 상태("새 알림이 없어요"·"방문 일정·리포트·정산 소식이 생기면 여기에 모여요."·CTA "예약 보기")만 깔끔하게 보입니다.
- **시드 자체는 그대로** — `seedNotifs()`(4장: `nt-visit`·`nt-d1`·`nt-report`·`nt-coupon`) · `seedCoupons()`(2장: `cp-eval`·`cp-10000`) · `seedAccount()`(TT-261021-7302·박서준 선생님·8회권 5회) · `defaultSessions()` 는 이름·값 한 글자도 바꾸지 않았습니다.

## 3. 기록 > 일지 쓰기 하위 탭 정적 시연 폼 점검

- 고객 모드에서는 v120 `syncJournalViewpoint119()` 가 `#journalSub107 [data-js107="write"]` 를 `hidden` 으로 두고, `journal('record')` 의 `sub107('read')` 가 `#screen-journal` 안 모든 `[data-js107="write"]` 판을 `hidden` 처리합니다. CSS `[hidden]{display:none!important}` 가 우선합니다.
- 실화면(Chromium, 실제 신규 가입) 확인: `writeTab = {hidden:true, display:none}`, `writePane = {hidden:true, display:none, offsetHeight:0}` — **노출 0**. 기록>회차 기록은 v134 와 같은 빈 상태(회복 타임라인 "아직 방문 기록이 없어요"·후기 빈 상태)만 보이고 `오늘의 운동`·`오늘의 통증`·`선생님 메모`·`박서준`·`3 / 10` 글자 0건입니다. **추가 코드 변경 없음**(이미 노출되지 않음을 확인·테스트로 고정).

## 4. v129 C3(`scrollbar-gutter:stable` 2개) 원인과 정리

- 원인: 실제 선언은 마지막 `@media (min-width:1024px)` 블록 안 `.app{scrollbar-gutter:stable}` **1개**뿐이고, 나머지 1개는 바로 앞 주석 `/* v129 · PC 헤더 64px 고정 · scrollbar-gutter:stable */` 의 글자였습니다.
- 정리: **선언은 그대로**, 주석 글자만 `scrollbar-gutter stable`(같은 23자, 콜론만 공백으로)로 바꿔 `scrollbar-gutter:stable` 이 1개만 세어지게 했습니다. **CSS 길이는 537,021자 그대로(+0)** — v134 의 `STYLE.length === 537021` 계약도 그대로 통과합니다.
- `app.v129.test.js` C3 는 수정 없이 43/0 으로 통과합니다(v134 때 42/1).

## 5. 기존 계약 영향 — 없음(검증으로 확인)

- `app.test.js` J2~J23(시연 알림 4건·배지 4·쿠폰 2장·WELCOME 등록 3장) · J71/J73(손상 JSON 시드 복원 2장/4건) · v118 알림 설정(시드 4건) · v69(둘러보기 배지 숨김) · v39(알림 4건·배지 4) 모두 devtools/데모 경로라 그대로 통과합니다.
- v133 `첫 빈자리` 정렬 · v134 `freshAccount()` 빈 계정·`freshAfterSignup134` · v129 `#notifPin129` 상시 안내 · v132 시작 화면 수납 · v131 11px 바닥/1명 모드 · v128 토스 블루 · v130 전화번호 nowrap 그대로.
- 시드 예약(`TT-261021-7302`·박서준 선생님) 정리는 v133·v134 와 같이 **보류**입니다(73개 파일·159회 계약).

## 6. 실화면 캡처 (`downloads/v135-shot/`, Chromium 390·1280)

OTP·intake 서버만 가짜 응답으로 막고 **__TT_DEVTOOLS__·?auth=demo 없이** 시작하기 → 010-9999-8888 → 인증 123456 → 이름 김신규 → 전체 동의하고 시작을 실제로 눌러 가입한 직후 화면입니다. 전 화면 가로 넘침 0 · JS 오류 0 · 시드/시연 문구 0건.

| 파일 | 화면 | 확인 |
|---|---|---|
| `v135_390_01_home.png` | 390×844 홈 | 헤더 알림 벨에 점/배지 **없음**(`#notifDot` display:none, hidden, "0") · 다음 방문 0건 · 보유 회차권 0회 · 토스트 "김신규 님, 가입을 마쳤어요." |
| `v135_390_02_notif_sheet.png` | 390 알림함 시트 | `[상시 안내]` 접힘 + **"새 알림이 없어요"** 빈 상태(CTA 예약 보기) · 분류 칩 숨김 · 알림 0건 · "모두 읽음" 비활성 |
| `v135_390_02b_notif_pin_open.png` | 390 상시 안내 펼침 | 취소·환불(24시간 전 100% / 이내 50%) · 첫 방문 평가 무료 · 비의료 안내 · 고객센터 `010-9218-8577` |
| `v135_390_03_mypage.png` | 390 내 정보 | 김신규 · 벨 아이콘 점 없음 · 쿠폰함 **0** · 이용내역 0회 · 보유 회차권 0회 · 적립 0P · 평가·동의 기록 "0회 · 서명 전" · 푸터 "똑똑쌤 v135" |
| `v135_390_04_coupon_sheet.png` | 390 쿠폰함 시트 | **"사용 가능 0장"** · **"보유한 쿠폰이 없어요"** 빈 상태(CTA 쿠폰 코드 등록) · 시연 쿠폰 2장 0건 |
| `v135_390_05_journal_record.png` | 390 기록>회차 기록 | 일지 쓰기 탭 없음 · 회복 타임라인 "아직 방문 기록이 없어요" · 완료된 방문 후기 빈 상태 |
| `v135_1280_01_home.png` | 1280×800 홈 | PC 2단: 벨 점 없음 · 다음 방문 0건 · 보유 회차권 0회 · 가로 넘침 0 |
| `v135_1280_02_notif_sheet.png` | 1280 알림함 시트 | 상시 안내 + "새 알림이 없어요" 빈 상태 |
| `v135_1280_03_mypage.png` | 1280 내 정보 | 김신규 · 쿠폰함 0 · 0회·0P·0회 |
| `v135_1280_04_coupon_sheet.png` | 1280 쿠폰함 시트 | "사용 가능 0장" · "보유한 쿠폰이 없어요" |

- 새로고침(재부팅) 시뮬레이션(jsdom, 저장소 복사 후 재부팅): 알림 0건·벨 배지 숨김·쿠폰 0장·`ttokttok_notifs_v1='[]'`·`ttokttok_coupons_v1='[]'`·`[상시 안내]` 유지 확인.

## 7. 버전·테스트

- 버전 표기: `meta[name="app-version"]` v135, 마이페이지 푸터 `#mpVer121` v135, 설정 시트 `#setVer98` v135.
- 기존 `tests/app*.test.js` 81파일의 `v134` → `v135`(기존 관례) · `tests/qa_gate.py` 스위트 목록에 `app.v135.test.js` 추가.
- 신규 `tests/app.v135.test.js` (**61항목**)
  - A1~A5 버전(v135 · 옛 표기 v134 없음)
  - B1~B8 CSS 예산(≤558,000 · 여유 ≥20,000 · `@media` ≤180 · 빈 미디어 없음) · v135 CSS +0(537,021자) · v129 C3 `scrollbar-gutter:stable` 선언 1개 · v133 정렬·v132 수납·v131/v128/v129/v130 계약 유지
  - C1~C10 분리 설계(정적): `seedNotifs`·`seedCoupons` 시드 불변 · `seedNotifId135` · `notifStore`/`couponStore` `realSignup134()` 분기 · `syncReevalNotifs` 고객 기록 기준 · `freshAfterSignup134` 에서 `[]` 저장·`renderNotifs`/`renderCoupons` · `#notifChips` 숨김 · `#notifPin129` 유지 · v134 계약 유지
  - D1~D23 jsdom **실제 신규 가입**: 가입 전 시드 계약 → 가입 완료 → 알림 0건·저장소 `[]`·배지 숨김·쿠폰 0장·홈/알림함/쿠폰함/내 정보/기록>회차 기록(일지 쓰기 탭·정적 폼 노출 0) 확인 → **저장소 복사 후 재부팅**으로 새로고침 뒤 빈 상태 유지·`[상시 안내]` 유지 확인 · JS 오류 0
  - E1~E7 기존 계약 보존: `__TT_DEVTOOLS__` 가입(시드 계정·알림 4장·쿠폰 2장) · `?auth=demo`(시드 계정·알림 4장·분류 칩 4개·쿠폰 2장) · `?fresh=1` · 기존 회원(`existing=true`) · 저장 계정 기기 새 가입
  - F1~F8 정책 불변(가격·환불·dry_run·단일 파일·첫 방문 평가 무료·수케어 없음·비교하기 없음·고객센터 번호·qa_gate 등록) · `DESIGN-v135.md` 기록 · `downloads/v135-shot` 캡처 5종 존재

## 8. 검증 (최종 빌드 기준)

| 검사 | 결과 |
|---|---|
| jsdom `app.v135.test.js` (node20) | **61 통과 / 0 실패** |
| jsdom `app.v134.test.js` | **66 통과 / 0 실패** |
| jsdom `app.v133.test.js` | **38 통과 / 0 실패** |
| jsdom `app.v132.test.js` | **52 통과 / 0 실패** |
| jsdom `app.v131.test.js` | **57 통과 / 0 실패** |
| jsdom `app.v130.test.js` | **27 통과 / 0 실패** |
| jsdom `app.v129.test.js` (C3 포함) | **43 통과 / 0 실패** |
| jsdom `app.v61.test.js` (가입 흐름) | **62 통과 / 0 실패** |
| jsdom `app.v46.test.js` | **87 통과 / 0 실패** |
| jsdom `app.test.js` PART 1~4 (node20, `--max-old-space-size=1400`) | **1,186 통과 / 0 실패** (337·310·286·253) |
| jsdom 영향 스위트 | 전부 0 실패 — v79 65 · v98 57 · v81 69 · v87 101 · v89 32 · v90 42 · v60 100 · v70 30 · v82 69 · v69 31 · v39 55 · v118 60 · v116 73 · v117 67 · v120 30 · v104 31 · v111 27 · v112 39 · v121 26 · v122 48 · v123 51 · v124 57 · v125 57 · v126 33 · v127 48 · v128 40 |
| `qa_v24.py` QA_PART 1~8 | **1,261 통과 / 0 실패** (250·135·94·172·172·94·172·172) |
| 대비 `contrast_v45.py` 4폭(375·390·768·1280) | 4폭 모두 **본문 위반 0 · UI 경계 <3:1 0건** |
| `skel_fit_v65.py` | **240 통과 / 0 실패** |
| `print_align_v50.py` + `print_pdf_v51.py` | **82 통과 / 0 실패** · **108 통과 / 0 실패** |
| `format_scan_v51.py --gate` | 화면 37곳 · 글자 노드 1,545개 · **어긋난 표기 0건** |
| Chromium E2E `base,v17,v18` | **461 통과 / 0 실패** |
| v135 실화면 캡처 10컷(390·1280) | 전부 가로 넘침 0 · JS 오류 0 · 시드/시연 문구 0건 · 벨 점/배지 display:none · 쿠폰 0장 |
| CSS 예산 | **537,021자**(v134 와 동일, **+0자**) · 상한 558,000 · **여유 20,979** · `@media` 178 · 중괄호 5,731/5,731 |
| index.html | **2,805,507B** (v134 2,803,775B → +1,732B) · 2,554,440자 |

> node 실행은 `/workspace/.tools/node20/bin/node`(v20.19.1). 모든 실행은 포그라운드 `timeout`(백그라운드 `nohup`·대기 루프 없음).

## 9. 산출물

- `DESIGN-v135.md` (이 문서)
- `tests/app.v135.test.js` · `tests/qa_gate.py`(스위트 추가) · `tests/app*.test.js` 버전 갱신 81파일
- `downloads/v135-shot/` — **10컷** (위 §6 표)
- 작업 기록(참고, 커밋 제외): `tmp/v135_probe.js` · `tmp/v135_probe_reload.js` · `tmp/v135_capture.py` · `tmp/v135_*.log` · `tmp/app.template.v134.bak` · `tmp/index.v134.bak`

## 10. 남은 확인 사항

1. **라이브 반영** — 토스 카드사 심사 완료 뒤 `gh-pages` 를 v116 → v135 로 올릴지 (이번에도 손대지 않음).
2. **평가지 시드 저장소(`ttokttok_assess_v1`)·목표 시드(`goalStore`)** — v134 와 같이 저장소 자체는 남아 있지만 새 고객 화면 노출은 0(v134 검증). 이번 판 범위 밖.
3. **시드 예약 정리(보류)** — `TT-261021-7302`·박서준 선생님 시드 예약 자체와 그 계약(73파일·159회)은 v133·v134 와 같이 보류.
4. **알림 실발송** — 중계 서버는 여전히 `dry_run`. 앱 안 알림함만 이 기기에 저장된다.
5. **CSS 여유 20,979자** — 이번 판도 CSS 추가 0자. 다음 버전에서 CSS를 더하기 전에 주석·줄바꿈 정리부터 해야 한다.

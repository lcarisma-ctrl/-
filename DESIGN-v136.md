# 똑똑쌤 v136 — 알림함 헤더 정렬 + 신규 가입 실사용 문구 마감 (2026-12-20)

> v135(`main` `f3bd2d0`)에 이어 `main` 브랜치에서만 작업·커밋했습니다.
> **`gh-pages`(라이브 v116, `4aa294d`)는 수정·푸시하지 않았습니다** — 토스페이먼츠 카드사 심사(`SB_glcariprv4`)가 끝날 때까지 라이브는 v116 그대로입니다.
> 가격(회당 90,000원 VAT 포함 · 첫 방문 평가 무료 · 10회권 900,000원 · 보호자 5% 45,000P)·수수료·환불 정책(24시간 전 100% / 이내 50%)·
> `dry_run`·단일 파일 구조(`src/app.template.html` → `index.html`)·결제 3단계 기본 선택 `첫 방문 평가 무료(0원)`·v128 토스 블루(`#3182F6` / `#1B64DA`) 토큰·
> v129 PC 헤더 `64px` 고정(`scrollbar-gutter:stable`, 선언 1개)·v131 선생님 1명 필터(`.is-solo131`)·11px 글자 바닥·v132 375×812 시작 화면 수납·
> v133 선생님 카드 `첫 빈자리` 정렬(`#teacherList .t94c .t-trust90>.t90-i:last-child{align-items:flex-start;text-align:left}`)·v134 빈 계정 초기화(`freshAccount()`)·
> v135 실제 신규 가입 알림·쿠폰 시연 저장소 분리(`seedNotifs`·`couponStore`·`realSignup134()`·`freshAfterSignup134`)는 그대로입니다.
> 고객센터 번호(`010-9218-8577` / `031-919-8577`)도 미변경. `수케어` 표기 없음 · '선생님 비교하기' 미추가 유지.
> **CSS 는 +165자** — 537,021자 → **537,186자**(상한 558,000, 여유 **20,814자**) · `@media` 178 → 179 · 중괄호 5,733/5,733.
> 시드 예약(`TT-261021-7302`·박서준 선생님) 정리는 v133·v134·v135 와 같이 **보류**입니다(73개 파일·159회 계약).

## 0. 왜 했나 (v135 실화면 캡처 잔여 흠)

v135 실화면 캡처(`v135_390_02_notif_sheet.png` · `v135_390_04_coupon_sheet.png`)에서 두 가지 미세한 흠이 확인됐습니다.

1. **알림함 헤더 정렬** — `#notifSheet` 헤더 줄의 `모두 읽음` 알약(`#notifReadAll`)이 우측 `×` 닫기 버튼(`.sheet-close-top`)보다 아래로 내려와 보이고(390 실측 6.0px, 1280 실측 8.0px 아래/위), 가로로 2.0px 붙어 있었습니다.
2. **실사용 화면에 남은 체험·시연 문구** — 실제 신규 가입(`realSignup134()`) 뒤
   - 쿠폰함: `* 체험 코드: WELCOME · TTOKTTOK → 5,000원 추가 할인 쿠폰` + placeholder `쿠폰 코드 입력 (예: WELCOME)`
   - 알림함 하단: `* 알림은 이 기기에만 저장돼요. 알림을 누르면 관련 화면으로 이동하고, 발송 전 문구를 미리 볼 수 있어요(실제 발송 없음).`

## 1. 원인

1. **세로 어긋남** — 두 버튼 모두 터치 바닥 JS(`touchPill`/`touchFloor`)로 44×44px 이 됩니다.
   `×` 닫기 버튼(`.sheet-close-top{top:16px}`)의 중심은 시트 위에서 **38px** 고정입니다.
   헤더 줄(`.sheet-scroll > .sheet-head-row`)은 모바일에서 핸들(10+4=14px) + `.sheet-scroll` 위 여백 2px + `padding-top:6px` 뒤 44px 알약이 놓여 중심이 **44px**, 데스크톱(1024+)에서는 핸들이 `display:none` 이라 중심이 **30px** — 그래서 모바일은 6px 아래, 데스크톱은 8px 위로 어긋났습니다.
2. **가로 2px** — 헤더 줄 오른쪽 여백이 `calc(var(--pad-x) + 44px)`(18+44=62px)인데, 닫기 버튼은 `right:16px` + 44px 이라 왼쪽 끝이 오른쪽에서 60px → 알약과 2px 밖에 안 떨어졌습니다.
3. **문구 노출** — v135 는 알림·쿠폰 *저장소*만 비웠고, 쿠폰함 체험 코드 안내와 알림함 하단 시연 문구는 HTML 정적 문구라 실제 신규 가입 고객에게도 그대로 보였습니다. placeholder 의 `(예: WELCOME)` 도 같은 체험 코드를 알려 주는 글자였습니다.

## 2. 정렬 수정 — CSS 2곳(같은 길이 치환 1 + 미디어 규칙 1)

```css
/* 기존 */ .sheet-scroll > .sheet-head-row{...;padding:6px calc(var(--pad-x) + 44px) 8px var(--pad-x);...}
/* v136 */ .sheet-scroll > .sheet-head-row{...;padding:0 calc(var(--pad-x) + 52px) 8px var(--pad-x);...}
/* 끝에 추가 */ @media(min-width:1024px){.sheet-scroll > .sheet-head-row{padding-top:14px}}
```

- **오른쪽 여백 +8**(44 → 52): 알약 오른쪽 끝이 닫기 버튼 왼쪽에서 **10.0px** 떨어집니다(390·1280 동일, 목표 8~12px).
- **위 여백**: 모바일은 `padding-top:0` → 알약 중심 = 14(핸들)+2(스크롤 위 여백)+0+22 = **38px** = 닫기 버튼 중심.
  데스크톱(1024+, 핸들 없음)은 미디어 규칙으로 `padding-top:14px` → 0+2+14+22 = **38px** = 닫기 버튼 중심.
- 같은 헤더 줄을 쓰는 선생님 알림함(`#tpNotiSheet`)도 같은 기준으로 함께 맞습니다.
- **실측 (Chromium, 실제 신규 가입 직후, 390×844 · 1280×800)**

| 폭 | 항목 | v135 (전) | v136 (후) |
|---|---|---:|---:|
| 390 | `#notifReadAll` centerY | 452.83 | **470.08** |
| 390 | `#notifSheet .sheet-close-top` centerY | 446.83 | **470.08** |
| 390 | centerY 차이 | 6.00px | **0.00px** |
| 390 | 가로 간격(닫기 left − 알약 right) | 2.00px | **10.00px** |
| 1280 | `#notifReadAll` centerY | 294.08 | **294.08** |
| 1280 | `#notifSheet .sheet-close-top` centerY | 302.08 | **294.08** |
| 1280 | centerY 차이 | 8.00px | **0.00px** |
| 1280 | 가로 간격 | 2.00px | **10.00px** |

## 3. 문구 분리 — `realSignup134()` 경로에서만 실사용 안내로

`syncRealCopy136()` 한 함수가 `realSignup134()` 로 분기해 **쿠폰함 체험 코드 안내(`#couponNote136`)** 를 `hidden` 처리하고, **쿠폰 코드 placeholder** 의 `(예: WELCOME)` 를 떼고, **알림함 하단 문구(`#notifNote`)** 를 실제 안내로 바꿉니다.

```js
function syncRealCopy136() {
  var real = false;
  try { real = realSignup134(); } catch (eSc136a) {}
  var cn = document.querySelector('#couponNote136');
  if (cn) cn.hidden = real;
  var cc = document.querySelector('#couponCode');
  if (cc) cc.setAttribute('placeholder', real ? '쿠폰 코드 입력' : '쿠폰 코드 입력 (예: WELCOME)');
  var nn = document.querySelector('#notifNote');
  if (nn) nn.textContent = real
    ? '* 알림은 이 기기에만 저장돼요. 알림을 누르면 관련 화면으로 이동해요.'
    : '* 알림은 이 기기에만 저장돼요. 알림을 누르면 관련 화면으로 이동하고, 발송 전 문구를 미리 볼 수 있어요(실제 발송 없음).';
}
try { syncRealCopy136(); } catch (eSc136) {}          /* 부팅 때 1회 — 새로고침 유지 */
/* ttFinishLogin — freshAfterSignup134 블록, renderCoupons() 뒤 */
try { syncRealCopy136(); } catch (eSc136b) {}       /* 가입 완료 직후 */
```

| 화면/요소 | 실제 신규 가입 (`realSignup134()` 참) | 시연·검증 모드 (`?auth=demo` · `__TT_DEVTOOLS__` · `?fresh=1` · 기존 회원) |
|---|---|---|
| 쿠폰함 체험 코드 안내 `#couponNote136` | **hidden** (`display:none`) | 원문 그대로 — `* 체험 코드: WELCOME · TTOKTTOK → 5,000원 추가 할인 쿠폰` |
| 쿠폰 코드 placeholder `#couponCode` | `쿠폰 코드 입력` | `쿠폰 코드 입력 (예: WELCOME)` |
| 알림함 하단 `#notifNote` | `* 알림은 이 기기에만 저장돼요. 알림을 누르면 관련 화면으로 이동해요.` | 원문 그대로 — `… 발송 전 문구를 미리 볼 수 있어요(실제 발송 없음).` |
| v135 알림·쿠폰 저장소 | 빈 상태(0건·0장) 유지 | 시드 그대로(`seedNotifs` 4장 · `seedCoupons` 2장) |

- HTML 원문(정적 마크업)은 한 글자도 바꾸지 않았고 `id="couponNote136"` 만 붙였습니다. 숨김은 전역 `[hidden]{display:none!important}` 로 처리합니다.
- v135 `freshAfterSignup134` 블록의 순서(`saveAccount → 저장소 비움 → renderNotifs → renderCoupons → syncRealCopy136 → renderAccount …`)와 `seedNotifs()`·`seedCoupons()`·`seedAccount()` 시드 자체는 그대로입니다.

## 4. 추가 점검 — 실제 신규 가입 주요 화면에 남은 체험·시연 문구

390·1280 실제 신규 가입 직후 **홈 · 내 정보 · 기록>회차 기록 · 알림함(시트) · 쿠폰함(시트)** 의 보이는 글자(`innerText`)를 `체험 코드`·`시연`·`미리보기`·`실제 발송 없음`·`발송 전 문구`·`WELCOME`·`TTOKTTOK` 로 전수 검색:

| 화면 | 390 | 1280 | 조치 |
|---|---:|---:|---|
| 홈 `#screen-home` | 0건 | 0건 | 그대로 |
| 내 정보 `#screen-mypage` | 0건 | 0건 | 그대로 |
| 기록>회차 기록 `#screen-journal` | 0건 | 0건 | 그대로 |
| 알림함 `#notifSheet .sheet-scroll` | 0건 (수정 후) | 0건 (수정 후) | `#notifNote` 실사용 안내로 교체 |
| 쿠폰함 `#couponSheet .sheet-scroll` | 0건 (수정 후) | 0건 (수정 후) | `#couponNote136` hidden · placeholder 정리 |

- v129 상시 안내(`#notifPin129`, 취소·환불·첫 방문 평가 무료·비의료·고객센터)는 그대로 두었습니다.
- `notifPin129`·알림 0건 빈 상태(“새 알림이 없어요”·CTA 예약 보기)·`#notifChips` 숨김도 v135 그대로입니다.
- 시연·관리자·선생님 전용 화면(관리자 콘솔의 `시연용` 문구 등)은 이번 범위 밖으로 두었습니다(개발 도구·역할이 있을 때만 열림).

## 5. 실화면 캡처 (`downloads/v136-shot/`, Chromium 390·1280)

OTP·intake 서버만 가짜 응답으로 막고 **__TT_DEVTOOLS__·?auth=demo 없이** 시작하기 → 010-9999-8888 → 인증 123456 → 이름 김신규 → 전체 동의하고 시작을 실제로 눌러 가입한 직후 화면입니다. 전 화면 가로 넘침 0 · JS 오류 0 · 체험/시연 문구 0건.

| 파일 | 화면 | 확인 |
|---|---|---|
| `v136_390_01_home.png` | 390×844 홈 | 알림 벨 점/배지 없음 · 다음 방문 0건 · 보유 회차권 0회 · 토스트 “김신규 님, 가입을 마쳤어요.” |
| `v136_390_02_notif_sheet.png` | 390 알림함 시트 | `모두 읽음` ↔ `×` centerY **470.08 / 470.08 (0.00px)** · 간격 **10.0px** · 하단 문구 실제 안내만 · “새 알림이 없어요” · 상시 안내 접힘 |
| `v136_390_02b_notif_pin_open.png` | 390 상시 안내 펼침 | 취소·환불(24시간 전 100% / 이내 50%) · 첫 방문 평가 무료 · 비의료 안내 · 고객센터 `010-9218-8577` |
| `v136_390_03_mypage.png` | 390 내 정보 | 김신규 · 쿠폰함 0 · 이용내역 0회 · 보유 회차권 0회 · 푸터 “똑똑쌤 v136” |
| `v136_390_04_coupon_sheet.png` | 390 쿠폰함 시트 | 체험 코드 안내 **없음** · placeholder “쿠폰 코드 입력” · “사용 가능 0장” · “보유한 쿠폰이 없어요” |
| `v136_390_05_journal_record.png` | 390 기록>회차 기록 | 일지 쓰기 탭 없음 · 회복 타임라인 “아직 방문 기록이 없어요” |
| `v136_1280_01_home.png` | 1280×800 홈 | PC 2단 · 벨 점 없음 · 다음 방문 0건 · 가로 넘침 0 |
| `v136_1280_02_notif_sheet.png` | 1280 알림함 시트 | centerY **294.08 / 294.08 (0.00px)** · 간격 **10.0px** · 실제 안내만 |
| `v136_1280_03_mypage.png` | 1280 내 정보 | 김신규 · 쿠폰함 0 · 0회·0P·0회 · v136 |
| `v136_1280_04_coupon_sheet.png` | 1280 쿠폰함 시트 | 체험 코드 안내 없음 · placeholder “쿠폰 코드 입력” · “사용 가능 0장” |

- 새로고침(재부팅) jsdom 검증: 실사용 알림 문구·`#couponNote136` hidden·placeholder·빈 알림/쿠폰·`[상시 안내]` 모두 유지.

## 6. 기존 계약 영향 — 없음(검증으로 확인)

- `app.test.js` J13~J15(WELCOME 등록 3장) · J71/J73 · v118 쿠폰 코드 등록 · v79/v98/v81/v87/v89/v90/v60/v70/v82/v69/v39/v116/v117/v120~v135 모두 종전 계약이 devtools/데모 경로라 그대로 통과합니다.
- v133 `첫 빈자리` 정렬(`t90-i:last-child`) · v134 `freshAccount()`·`freshAfterSignup134` · v135 `seedNotifs`/`couponStore` 분리 · v129 `scrollbar-gutter` 선언 1개·`notifPin129` · v132 시작 화면 수납 · v131 11px 바닥/`.is-solo131` · v128 토스 블루 · v130 전화번호 nowrap 그대로.

## 7. 버전·테스트

- 버전 표기: `meta[name="app-version"]` v136, 마이페이지 푸터 `#mpVer121` v136, 설정 시트 `#setVer98` v136.
- 기존 `tests/app*.test.js` 82파일의 `v135` → `v136`(기존 관례) · `tests/qa_gate.py` 스위트 목록에 `app.v136.test.js` 추가.
- 신규 `tests/app.v136.test.js`
  - A1~A5 버전(v136 · 옛 표기 v135 없음)
  - B1~B9 CSS 예산(537,186 · 여유 20,814 · `@media` 179 · 중괄호 균형) · 헤더 줄 규칙 2개 · 이전 계약 유지
  - C1~C8 문구 분리 설계(정적): `couponNote136`·`notifNote` 원문 · `syncRealCopy136` · 부팅/가입 블록 호출 · v135/v134/v129 계약
  - D1~D21 jsdom **실제 신규 가입**: 가입 전 시연 계약 → 가입 완료 → 알림·쿠폰 0 · 실사용 문구(알림 문구 교체·쿠폰 안내 hidden·placeholder 예시 제거) → 홈/내 정보/기록 검사 → **저장소 복사 후 재부팅** 유지
  - E1~E5 기존 계약 보존: `__TT_DEVTOOLS__` · `?auth=demo` · `?fresh=1` · 기존 회원 로그인 → 원문 그대로
  - F1~F8 정책 불변(가격·환불·dry_run·단일 파일·첫 방문 평가 무료·수케어 없음·비교하기 없음·고객센터 번호) · qa_gate 등록 · `DESIGN-v136.md` · `downloads/v136-shot` 캡처 9종+ 존재

## 8. 검증 (최종 빌드 기준)

| 검사 | 결과 |
|---|---|
| jsdom `app.v136.test.js` (node20) | **56 통과 / 0 실패** |
| jsdom `app.v135.test.js` | **61 통과 / 0 실패** |
| jsdom `app.v134.test.js` · `v133` · `v132` · `v131` · `v130` · `v129` · `v61` · `v46` | **66 · 38 · 52 · 57 · 27 · 43 · 62 · 87 통과 / 전부 0 실패** |
| jsdom `app.test.js` PART 1~4 (node20, `--max-old-space-size=1400`) | **1,186 통과 / 0 실패** (337·310·286·253) — 긴 PART 1~3 은 같은 코드를 섹션 경계로 반씩(222+115·165+145·142+144) 실행, PART 4 는 통째 253 |
| jsdom 영향 스위트 | 전부 0 실패 — v79 65 · v98 57 · v81 69 · v87 101 · v89 32 · v90 42 · v60 100 · v70 30 · v82 69 · v69 31 · v39 55 · v118 60 · v116 73 · v117 67 · v120 30 · v104 31 · v111 27 · v112 39 · v121 26 · v122 48 · v123 51 · v124 57 · v125 57 · v126 33 · v127 48 · v128 40 |
| `qa_v24.py` QA_PART 1~8 | **1,261 통과 / 0 실패** (250·135·94·172·172·94·172·172) |
| 대비 `contrast_v45.py` 4폭(375·390·768·1280) | 4폭 모두 **본문 위반 0 · UI 경계 <3:1 0건** |
| `skel_fit_v65.py` | **240 통과 / 0 실패** |
| `print_align_v50.py` + `print_pdf_v51.py` | **82 통과 / 0 실패** · **108 통과 / 0 실패** |
| `format_scan_v51.py --gate` | 화면 37곳 · 글자 노드 1,545개 · **어긋난 표기 0건** |
| Chromium E2E `base,v17,v18` | **461 통과 / 0 실패** |
| v136 실화면 캡처 10컷(390·1280) | 전부 가로 넘침 0 · JS 오류 0 · 체험/시연 문구 0건 · centerY **0.00px**(390 470.08=470.08 · 1280 294.08=294.08) · 간격 **10.0px** |
| CSS 예산 | **537,186자**(v135 537,021 → **+165자**) · 상한 558,000 · **여유 20,814** · `@media` 179 · 중괄호 5,733/5,733 |
| index.html | **2,807,018B · 2,555,481자** (v135 2,805,507B · 2,554,440자 → +1,511B · +1,041자) |

> node 실행은 `/workspace/.tools/node20/bin/node`(v20.19.1). 모든 실행은 포그라운드 `timeout` 만 사용.

## 9. 산출물

- `DESIGN-v136.md` (이 문서)
- `tests/app.v136.test.js` · `tests/qa_gate.py`(스위트 추가) · `tests/app*.test.js` 버전 갱신 82파일(v134·v135 B5 CSS 길이 537,186 갱신)
- `downloads/v136-shot/` — 10컷 (위 §5 표)
- 작업 기록(참고, 커밋 제외): `tmp/v136_probe.py` · `tmp/v136_capture.py` · `tmp/app.template.v135.bak` · `tmp/index.v135.bak`

## 10. 남은 확인 사항

1. **라이브 반영** — 토스 카드사 심사 완료 뒤 `gh-pages` 를 v116 → v136 으로 올릴지 (이번에도 손대지 않음).
2. **시드 예약 정리(보류)** — `TT-261021-7302`·박서준 선생님 시드 예약 자체와 그 계약은 v133·v134·v135 와 같이 보류.
3. **알림 실발송** — 중계 서버는 여전히 `dry_run`. 앱 안 알림함만 이 기기에 저장된다.
4. **관리자·선생님 시연 화면 문구** — 이번 판은 실제 신규 가입 고객(고객 모드)의 홈·내 정보·알림함·쿠폰함·기록만 점검했다.
5. **CSS 여유 20,814자** — v136 은 +165자. 다음 버전에서 CSS 를 더하기 전에 주석·줄바꿈 정리부터 해야 한다.

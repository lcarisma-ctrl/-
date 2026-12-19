# 똑똑쌤 v131 — 선생님 1명 찾기 필터 정리 · 홈 첫 화면 밀도 · 11px 글자 바닥 (2026-12-19)

> v130(`main` `45d143f`)에 이어 `main` 브랜치에서만 작업·커밋했습니다.
> **`gh-pages`(라이브 v116, `4aa294d`)는 수정·푸시하지 않았습니다** — 토스페이먼츠 카드사 심사(`SB_glcariprv4`)가 끝날 때까지 라이브는 v116 그대로입니다.
> 가격(회당 90,000원 VAT 포함 · 첫 방문 평가 무료 · 10회권 900,000원 · 보호자 5% 45,000P)·수수료·환불 정책(24시간 전 100% / 이내 50%)·
> `dry_run`·단일 파일 구조(`src/app.template.html` → `index.html`)·결제 3단계 기본 선택 `첫 방문 평가 무료(0원)`·v128 토스 블루(`#3182F6` / `#1B64DA`) 토큰·
> v129 PC 헤더 `64px` 고정(`scrollbar-gutter:stable`)·v125 1명 화면(`is-solo125`)은 그대로입니다.
> 고객센터 번호(`010-9218-8577` / `031-919-8577`)도 미변경(템플릿 내 2회 / 27회 그대로). `수케어` 표기 없음 · '선생님 비교하기' 미추가 유지.

## 0. 왜 했나

v130까지 화면을 정리하면서 v131에서 바로 눈에 거슬리는 네 가지를 잡았습니다.

1. **선생님 찾기 — 배정 가능한 선생님이 1명일 때 필터가 그대로 남아 있었다.** v125 `is-solo125`로 1명 화면(추천 레일 접기·상세 열)은 정리했지만, `#screen-teachers` 안에는 여전히 분야 필터 칩·보기 전환(리스트/내 주변)·정렬(가까운 순/추천 순)·찜 필터·권역/가능시간 필터·조건 줄이 그대로 있어, 1명뿐인 목록 위를 필터가 절반 가까이 차지했습니다.
2. **390px 홈 첫 화면이 한 화면을 38px 넘쳤다.** 홈 `scrollHeight` **882 / 844** — '보유 회차권'·'사업자 정보'가 첫 화면 밖으로 밀려 있었습니다.
3. **12px 미만 글자가 여러 곳에 남아 있었다.** 글자 토큰 `--fs-9`(9px) · `--fs-9h`(9.5px) · `--fs-10`(10px) · `--fs-10h`(10.5px)와 리터럴 `calc(9~10.5px * var(--fs-scale))` 16개 규칙.
4. **로그인 → 찾기 → 예약 / 선생님 홈 → 일정 → 환자 동선**을 실제 클릭으로 훑어 회귀가 없는지 확인했습니다.

## 1. 선생님 1명일 때 찾기 필터 접기 — `#screen-teachers.is-solo131`

### 분기 조건 (실데이터 건수 기준)

```js
/* v131 · 배정 가능한 선생님이 1명뿐이면 찾기 필터·정렬을 접는다 — 검색 + 선생님 카드 중심.
   patientTeachers() 실데이터 기준이라 2명 이상이 되면 is-solo131 클래스가 빠지며 기존 필터·정렬이 그대로 돌아온다. */
function teacherSolo131() {
  try { return patientTeachers().length < 2; } catch (e) { return false; }
}
function syncTeacherSolo131() {
  var scr = $('#screen-teachers');
  if (!scr) return false;
  var solo = teacherSolo131();
  scr.classList.toggle('is-solo131', solo);
  try { window.__ttokttokSolo131 = { solo: solo, total: patientTeachers().length }; } catch (e131) {}
  return solo;
}
```

- 호출 지점: `renderTeachers()` 맨 앞(`try { syncTeacherSolo131(); } catch (e131) {}`). 탭을 다시 열거나 목록을 다시 그릴 때마다 데이터로 다시 판정합니다.
- 판정은 `patientTeachers().length < 2` — **버튼·설정 스위치가 아니라 실제로 배정 가능한 선생님 수**입니다. 2명 이상이 되면 클래스가 자동으로 빠지고 기존 필터·정렬이 그대로 돌아옵니다.
- 확인용 훅: `window.__ttokttokSolo131 = { solo, total }`.

### 숨기는 것 (CSS, `display:none!important`)

| 선택자 | 무엇 | 390 실측 (solo → 여러 명) |
|---|---|---|
| `.t94-tool` | 보기 전환·정렬 줄 | y 186 · h 50 → 사라짐 |
| `.t94-tool2` | 찜 필터·권역·가능시간·필터·2열 줄 | y 250 · h 44 → 사라짐 |
| `#teacherFilters` | 전문분야 칩 줄 | y 134 · h 44 → 사라짐 |
| `#railLabelCat` | 카테고리 라벨(PC 레일) | 1280: y 234 · h 17 → 사라짐 |
| `#teacherApplied94` | 적용 조건 칩 | 숨김 |
| `#teacherQueryBar` | 검색어 조건 줄 | 숨김 |
| `#cond97` | 조건 요약 줄 | 숨김 |

**남기는 것**: 검색창(`#teacherSearchWrap94`, y 70 · h 50) · 결과 수(`#teacherResultCount94`, "1명의 선생님", y 128) · 선생님 카드 목록(`#teacherList`, y 159 · h 159, 1장) · 카드의 `예약` 버튼.
390px에서 선생님 카드는 **y 333 → y 159**로 올라와 첫 화면 안에 검색·카운트·카드·안내 한 줄이 전부 들어옵니다.
1280px solo에서도 `#teacherList`가 **y 461 → y 156**.

### 데이터 스위치로 왕복 확인 (`tests/app.v131.test.js` C·D·E)

- C1~C10 (390, 1명): `is-solo131` 붙음 · `__ttokttokSolo131 = {solo:true,total:1}` · 필터/정렬/조건 줄 `display:none` · 검색창·결과 수는 그대로 · 카드 1장·예약 버튼 존재 · **검색 동작**(없는 이름 → 0명, 지우면 1명) · JS 오류 0.
- D1~D5 (390, 개발 도구 14명): `is-solo131` 없음 · 필터/정렬/보기 전환 `display:flex` 복귀 · 분야 필터(뇌졸중) 동작 · 정렬 탭 2칸 그대로 · 조건 줄(`#cond97`) 복귀.
- E1~E4 (스위치): `__ttGetTeachers82()`에 선생님 1명을 push → 탭 재진입 시 `is-solo131`이 **자동으로 빠짐**(카드 2장 · "2명의 선생님") → pop → 다시 붙음.

## 2. 390 홈 첫 화면 밀도 (`@media(max-width:430px)`)

**원인**: 390×844에서 홈 `scrollHeight`가 882로 첫 화면을 38px 넘쳤습니다(히어로 244px + 장식 캡션 26px가 주범).

```css
@media(max-width:430px){
  #homeSimple81 .d3-hero{height:204px}
  #homeSimple81 .d3-hero img{height:204px!important}
  #homeSimple81 .d3-hero-line{display:none}          /* 장식 캡션 '선생님이 집으로 옵니다' — DOM에는 남기고 CSS로만 숨김 */
  #homeSimple81 .d3-rail-head{margin-top:12px}
  #homeSimple81 .d3-dots{margin-top:4px}
  #homeSimple81 .d3-wallet{margin-top:10px}
  #homeSimple81 .d3-biz{margin-top:8px}
  #entryGate .gate-legal{line-height:1.36}           /* 4절 참고 — 11px 고지가 390×844에서 4px 넘치던 보정 */
}
```

**적용 범위는 ≤430px뿐** — PC(≥1024px) 히어로 규칙(`min-height:392px` · `img height:100%!important`)은 그대로입니다(v131 B8·v124 계약).

| 390×844 실측 (Playwright) | v130 | v131 | 변화 |
|---|---:|---:|---:|
| 홈 `scrollHeight / innerHeight` | 882 / 844 | **844 / 844** | **−38px · 한 화면 수납** |
| `.d3-hero` 높이 | 244 | **204** | −40px |
| `.d3-hero-line` | 표시 (26px) | **숨김** (DOM 유지) | −26px |
| `#homeCta103` y · h | 322 · 56 | 282 · 56 | −40px |
| `.d3-rail-head` y | 427 | 379 | −48px |
| `#homeWallet103` y | 646 | 590 | −56px |
| `.d3-biz` y | 726 | 664 | −62px |

- 390 캡처: `downloads/v131-shot/v131_05_home_390.png` — 히어로·`방문 재활 예약하기`·`첫 방문 평가 무료 · 회당 60분`·다음 방문 레일·보유 회차권·`사업자 정보 · 요금·이용 규칙`이 한 화면에 들어옵니다.
- 1280 홈(`v131_15_home_1280.png`)은 그대로(히어로 448px · 2단).

## 3. 12px 미만 글자 바닥 — 최소 11px

### 글자 토큰 (모두 11px로 올림)

| 토큰 | v130 | v131 | 쓰는 곳 |
|---|---|---|---:|
| `--fs-9` | `calc(9px * var(--fs-scale))` | `calc(11px * var(--fs-scale))` | 3곳 (`.mp97-dot`·`.t97-lic`·`.ah-badge`) |
| `--fs-9h` | `calc(9.5px * …)` | `calc(11px * …)` | 6곳 |
| `--fs-10` | `calc(10px * …)` | `calc(11px * …)` | 11곳 |
| `--fs-10h` | `calc(10.5px * …)` | `calc(11px * …)` | 34곳 |

### 리터럴 `calc(9~10.5px * var(--fs-scale))` 규칙 16개 → 11px

`.tabbtn` · `.gate-legal` · `#entryGate .gate-legal` · `.t94-fcount` · `#teacherList .t94c .gb82` · `#teacherList .t94c .t90-k` ·
`#teacherList .t94c .t94-now` · `#teacherList .t94c .t94-price small` · `#screen-product .p94-note` · `.d3-v-av` ·
`#teacherList .t94c .t97-lic`(9.5→11) · `#teacherList .t94c .rating span`(10→11) ·
`@media(max-height:760px)`의 `#entryGate .gate-trust92`(10.5→11)·`#entryGate .gate-legal`(10→11) ·
`@media(max-height:660px)`의 `#entryGate .gate-trust92`(10→11)·`#entryGate .gate-legal`(9.5→11).

- `--fs-11h`(11.5px)·`--fs-12`(12px) 눈금과 그 밖의 큰 글자는 그대로.
- **검증**: CSS에 `calc(9|9.5|10|10.5px * var(--fs-scale))` **0개**(v131 B10). 실제 화면 캡처의 `getComputedStyle` 전수(12px 미만 텍스트 노드)에서도 **11.0px 78개 · 11.5px 129개**뿐 — 11px 미만 0개.

## 4. 시작 화면 1화면 수납 회귀 보정 (390×844)

11px 글자 바닥을 올리면서 시작 화면(진입 게이트) **법적 고지 `.gate-legal`**(390에서 5줄)가 10.5px → 11px로 커져 5줄 × 0.725px = **+3.6px** — `#entryGate`의 `scrollHeight`가 **845 → 848**(clientHeight 844)이 되어 E2E `base`의 `시작 화면 1화면 수납(스크롤 없음)` 2건이 실패했습니다(459 통과 / 2 실패).

- **보정**: `@media(max-width:430px)` 안에 `#entryGate .gate-legal{line-height:1.36}` 한 줄 추가(line-height 1.45 → 1.36, 글자 크기 11px 유지). 5줄이 76.8px로 **848 → 844** = `clientHeight`와 정확히 같아 다시 한 화면에 들어옵니다.
- 다른 폭 실측: 320×568 **568/568** · 768×1024 **1024/1024** · 1024×900 **900/900** · 1280×800 **800/800** (이 폭들은 해당 규칙 없이도 한 화면).
- 보정 후 E2E `base,v17,v18` 재실행: **461 통과 / 0 실패**.
- 참고: **375×812** 시작 화면은 v130부터 이미 845/812(33px 넘침)이고 v131도 843 — 이번 범위(390×844) 밖이라 손대지 않았습니다(6절 확인 사항).

## 5. 동선 점검 — 로그인 → 찾기 → 예약 / 선생님 홈 → 일정 → 환자

- **jsdom 스모크**(`tests/app.v131.test.js` G1~G9): 보호자 — 선생님 카드 → 상세 시트(`#teacherSheet.is-open`) → `이 선생님으로 예약`(`#bookSheet101.is-open`, `#screen-booking.is-active`) → 시트 닫기. 선생님 — 홈 → 일정 탭(`#screen-tp-schedule`, 달력 칸 28+개) → 환자 탭(`#screen-tp-journal`, 행 1+) → 환자 상세 전환(`#tpPatDetail103` 노출). **조작 중 JS 오류 0**.
- **실브라우저 클릭 동선**(`tmp/v131_flow2.py`, 390·1280 × 보호자·선생님): 보호자 390/1280 — 선생님 탭 → 카드 → 예약 시트 1단계(주소·증상·날짜·시간 채움) → 2단계 → 3단계 → 예약 탭. 선생님 390/1280 — 홈 → 일정 → 21일/24일 달력 칸 → 환자 탭 → 환자 상세 → 일지. **4개 동선 모두 `errors: []`**. 캡처는 `tmp/v131_before/flow2_*.png`(작업 기록, 커밋 제외).
- **Chromium E2E 핵심 묶음**(`E2E_ONLY=base,v17,v18`): **461 통과 / 0 실패**(4절 보정 후).

## 6. 버전·문서·계약

- 버전 표기: `meta[name="app-version"]` v131, 마이페이지 푸터 `#mpVer121` v131, 설정 시트 `#setVer98` v131.
- 계약 갱신: `tests/app*.test.js` 77개(`app.test.js`·`app.v130.test.js` 포함)의 `v130` → `v131`, `tests/qa_gate.py` 스위트 목록에 `app.v131.test.js` 추가.
- `tests/app.v130.test.js` B4: v130의 "552,362 → 537,362 이하(15,000자 이상 감량)"는 v131 추가분(+699자, 4절 게이트 보정 포함 +742자)으로 깨지므로 → **"14,000자 이상 감량 유지(552,362 → 538,000 이하)"**로 조정(v131의 CSS 상한 558,000·여유 20,000 계약(B1)은 그대로).
- 신규 `tests/app.v131.test.js` (**57항목**) — 버전(A1~A4) · CSS 예산·is-solo131 규칙·홈 밀도·PC 히어로 보존·11px 토큰/리터럴(B1~B14) · 1명 모드 동작(C1~C10) · 여러 명 모드 복귀(D1~D5) · 데이터 스위치 왕복(E1~E5) · 홈 첫 화면 핵심 요소(F1~F5) · 동선 스모크(G1~G9) · 정책 불변(H1~H5).

## 7. 검증 (최종 빌드 기준)

| 검사 | 결과 |
|---|---|
| jsdom `app.v131.test.js` (node20) | **57 통과 / 0 실패** |
| jsdom `app.v130.test.js` (node20) | **27 통과 / 0 실패** |
| jsdom `app.v80.test.js` 단독(포그라운드, timeout 90) | **36 통과 / 0 실패** (81초) |
| jsdom `app.v84.test.js` 단독(포그라운드, timeout 90) | **52 통과 / 0 실패** (49초) |
| jsdom `app.v46.test.js` (게이트 규칙) | **87 통과 / 0 실패** |
| jsdom `app.test.js` PART 1~4 (node20) | **1,186 통과 / 0 실패** (337·310·286·253) |
| `qa_v24.py` QA_PART 1~8 | **1,261 통과 / 0 실패** (250·135·94·172·172·94·172·172) |
| 대비 `contrast_v45.py` 6폭(320·375·390·768·1024·1280) | 6폭 모두 **본문 위반 0 · UI 경계 <3:1 0건** |
| `skel_fit_v65.py` | **240 통과 / 0 실패** |
| `print_align_v50.py` + `print_pdf_v51.py` | **82 통과 / 0 실패** · **108 통과 / 0 실패** |
| `format_scan_v51.py --gate` | 화면 37곳 · 글자 노드 1,543개 · **어긋난 표기 0건** |
| Chromium E2E 핵심 `base,v17,v18` | **461 통과 / 0 실패** (게이트 보정 후) |
| v131 실화면 캡처 21컷(390·1280) | 전부 `over=0` · JS 오류 0 |
| CSS 예산 | **537,967자** (상한 558,000, **여유 20,033**) · `@media` 177 · 중괄호 5,718/5,718 |
| index.html | 2,801,305B (v130 2,799,748B → **+1,557B**) · 2,550,255자 |

> node 실행은 `/workspace/.tools/node20/bin/node`(v20.19.1), 모든 실행은 `timeout`을 건 포그라운드(백그라운드 `nohup`·대기 루프 없음)로 돌렸습니다.
> `app.test.js` PART 1~4 · `v80` · `v84` · qa_v24 PART 2·4~8 · 대비 6폭 · skel/print/format 은 4절 게이트 `line-height` 한 줄 보정 직전 빌드에서 실행했고, 보정 후에는 `app.v131`·`app.v130`·`app.v46`·`qa_v24 PART 1·3`·E2E `base`를 재실행해 동일 결과를 확인했습니다(보정은 CSS 한 줄뿐이며 해당 스위트의 단언과 무관).

## 8. 산출물

- `DESIGN-v131.md` (이 문서)
- `tests/app.v131.test.js` (57항목) · `tests/app.v130.test.js`(B4 조정) · `tests/qa_gate.py`(스위트 추가) · `tests/app*.test.js` 버전 갱신 77파일
- `downloads/v131-shot/` — 390·1280 실화면 **21컷**
  - 핵심: `v131_01_gate_390.png`(시작 화면 1화면 수납) · `v131_05_home_390.png`(홈 밀도) · `v131_06_teachers_390.png`(1명 모드 — 검색+카드) · `v131_15_home_1280.png`(PC 그대로)
  - 그 밖: 로그인 시트·휴대폰·OTP(390), 예약·기록·내 정보·선생님 홈/일정/환자(390), 1280 전 화면 9컷
- 작업 기록(참고, 커밋 제외): `tmp/v131_after.py`(캡처) · `tmp/v131_flow2.py`(동선) · `tmp/v131_probe_*.py`(레이아웃 실측) · `tmp/v131_before/`·`tmp/v131_after/`

## 9. 남은 확인 사항

1. **라이브 반영** — 토스 카드사 심사 완료 뒤 `gh-pages`를 v116 → v131으로 올릴지(이번에도 손대지 않음).
2. **CSS 여유 20,033자** — v131 예산(여유 20,000 이상)을 33자 차이로 겨우 지킵니다. 다음 버전에서 CSS를 더하기 전에 v130 정리 스크립트(`tmp/v130_prune.py`)로 먼저 줄여야 합니다.
3. **375×812 시작 화면** — v130부터 있던 33px 넘침(v131 843/812). 아이폰 미니·SE 계열 폭이라 별도 판단이 필요하면 `@media(max-height:812px)` 보정을 검토합니다.
4. **알림 실발송** — 중계 서버는 여전히 `dry_run`. 실발송 전환 시 관리자 고지·알림함 문구를 함께 손봅니다.

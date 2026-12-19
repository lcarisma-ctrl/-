# 똑똑쌤 v134 — 신규 가입 빈 계정 초기화(freshAccount) · 시드 노출 차단 (2026-12-20)

> v133(`main` `e00008b`)에 이어 `main` 브랜치에서만 작업·커밋했습니다.
> **`gh-pages`(라이브 v116, `4aa294d`)는 수정·푸시하지 않았습니다** — 토스페이먼츠 카드사 심사(`SB_glcariprv4`)가 끝날 때까지 라이브는 v116 그대로입니다.
> 가격(회당 90,000원 VAT 포함 · 첫 방문 평가 무료 · 10회권 900,000원 · 보호자 5% 45,000P)·수수료·환불 정책(24시간 전 100% / 이내 50%)·
> `dry_run`·단일 파일 구조(`src/app.template.html` → `index.html`)·결제 3단계 기본 선택 `첫 방문 평가 무료(0원)`·v128 토스 블루(`#3182F6` / `#1B64DA`) 토큰·
> v129 PC 헤더 `64px` 고정(`scrollbar-gutter:stable`)·v131 선생님 1명 필터(`.is-solo131`)·11px 글자 바닥·v132 375×812 시작 화면 수납·
> v133 선생님 카드 `첫 빈자리` 정렬(`#teacherList .t94c .t-trust90>.t90-i:last-child{align-items:flex-start;text-align:left}`)은 그대로입니다.
> 고객센터 번호(`010-9218-8577` / `031-919-8577`)도 미변경. `수케어` 표기 없음 · '선생님 비교하기' 미추가 유지.
> **CSS 는 한 글자도 늘지 않았습니다** — v133 과 같은 **537,021자**(상한 558,000, 여유 **20,979자**) · `@media` 178 · 중괄호 5,731/5,731.

## 0. 왜 했나 (요약)

v133 §2 끝의 점검에서 확인한 버그입니다. 실제 신규 고객이 `__TT_DEVTOOLS__` 없이 **시작하기 → 휴대폰 문자 인증 → 이름 입력 → 전체 동의하고 시작**으로 가입해도, 직후 홈·예약·기록·내 정보에 시연 계정의 시드 데이터(`TT-261021-7302` · `박서준 선생님` · `서울 강남구 대치동` 예약 3건 + `8회권 5회`)가 그대로 남았습니다. 이번 판에서 **실제 신규 가입(`existing=false`) 완료 시 계정을 빈 계정(`freshAccount()`)으로 초기화**하고, 빈 계정 화면에 시드/시연 환자 데이터가 섞이지 않게 마감했습니다.

## 1. 원인

1. **첫 실행 계정은 시드** — `account = normalizeAccount(loadAccount() || (freshAccountMode ? freshAccount() : seedAccount()))`. 이 기기에 저장된 계정이 없으면 시드 계정(예약 3건·8회권 5회·1회권 0회·영수증 3건·동의 1건·시드 회차 2건)으로 열립니다.
2. **부팅 직후 시드를 바로 저장** — 계정 초기화 뒤 `saveAccount()`(v125 부근의 무조건 저장)가 실행돼, 시작 시점에 이미 `ttokttok_account_v3` 에 시드가 들어가 있었습니다. 그래서 "저장된 계정이 있는지"를 가입 시점에 다시 물으면 항상 참이 됩니다.
3. **`ttFinishLogin` 은 이름만 바꿈** — 실제 신규 가입(`existing=false`)도 `account.profile.name = name; saveAccount();` 뿐이었습니다. 예약·회차권·영수증·동의·회차는 시드 그대로.
4. **`freshAccount()` 에도 시드 회차** — `sessions: defaultSessions()` 가 들어 있어, 빈 계정으로 열어도 `박서준 선생님 5회차 8회권`·`이하늘 선생님 8회차 8회권` 두 건이 기록 탭에 남았습니다.
5. **계정 밖의 시연 환자(김순자 님) 데이터** — 이 기기에 한 번 심기는 시연 저장소(선생님 2분 일지, v81 평가지 2건, v60 재활 목표 3개, 평가 비교 차트의 시연 수치)가 고객 화면에 그대로 읽혀, 새 고객의 홈 "최근 4주 방문 1회 · 최근 일지 11.25 · 통증 3/10", 기록>회차 기록 "최근 방문 일지 김순자 님 · 박서준 선생님", 기록>평가 비교 "통증 7→4 · 재활 목표 · 회차별 변화", 내 정보 "평가 · 동의 기록 2회"로 보였습니다.
6. **계정이 바뀐 뒤 남은 화면 조각** — 부팅 때 시드로 그려 둔 `#bookingCount101`(예약 내역 3건), `#journalReviewList`(박서준 선생님 방문 완료 2건 + 시드 회차 2건), `#journalLatestBody`·`#todayMeta`·`#goalCardBody` 가 다시 그려지지 않거나 숨김만 되어 DOM 에 남았습니다.

## 2. 분기 설계 — `freshAfterSignup134`

```js
var bootStoredAccount134 = loadAccount();                        /* 시작할 때 저장 계정이 있었는지 (한 번만 읽는다) */
var accountFromSeed134 = !bootStoredAccount134 && !freshAccountMode;   /* 시드로 열린 기기인지 */
var account = normalizeAccount(bootStoredAccount134 || (freshAccountMode ? freshAccount() : seedAccount()));
...
function devTools134() { try { return window.__TT_DEVTOOLS__ === true; } catch (e) { return false; } }
...
var freshAfterSignup134 = !existing && accountFromSeed134 && !devTools134();
if (freshAfterSignup134) {
  account = normalizeAccount(freshAccount());
  if (name) account.profile.name = name;
  try { SafeStorage.setItem(REAL_SIGNUP134_KEY, '1'); } catch (eK134) {}   /* 이 기기 = 실제 신규 가입 고객 */
  saveAccount();
  renderAccount(); renderPasses(); renderReviews(); renderJournalV20(); syncChartCard134();
  __ttokttokV81.render(); __ttokttokHome81.render(); __ttokttokHome103.render();   /* 즉시 다시 그린다 */
} else {
  if (account && account.profile && name) { account.profile.name = name; saveAccount(); }   /* 기존 계약 그대로 */
}
```

| 경우 | `accountFromSeed134` | `existing` | devtools | 결과 |
|---|---:|---:|---:|---|
| **실제 신규 가입** (문자 인증 → 이름 → 시작, `__TT_DEVTOOLS__` 없음) | 참(저장 계정 없음) | `false` | 꺼짐 | **빈 계정 초기화** + `REAL_SIGNUP134_KEY='1'` |
| 기존 회원 로그인 (이 기기 사용자 행 있음 → 3단계 건너뜀) | 참/거짓 | `true` | 꺼짐 | 이름만 반영, 기존 동작 그대로 |
| 이미 저장된 계정이 있던 기기에서 새 가입 | 거짓 | `false` | 꺼짐 | 기존 계정 보존(이름만 변경) |
| 개발 도구 검증 모드 가입(`__TT_DEVTOOLS__=true`, v61·v79 계약) | 참 | `false` | 켜짐 | 기존 동작 그대로(시드 유지) |
| `?fresh=1` 시연·검증 모드 | 거짓(이미 빈 계정) | - | 무관 | 이미 빈 계정 — 이름만 반영(회차 `sessions` 도 빈 배열) |
| 시연·관리자 로그인(`?auth=demo`, devtools) | 참 | - | 켜짐 | 시드 계약 그대로(`TT-261021-7302`·`박서준 선생님`·`8회권 5회`·시드 회차 2건) |

- **`accountFromSeed134`** 는 부팅 때 `loadAccount()` 결과로 고정합니다(부팅 뒤 `saveAccount()` 가 시드를 저장해도 "시드로 열린 기기"인지 잃지 않게).
- **`devTools134()` 예외** — 기존 검증 계약(v61 가입 흐름 62항목·v79 테스트 콘솔 65항목 등)이 devtools 모드에서 시드 계정 위에서 동작하므로, 검증 모드에서는 초기화하지 않았습니다. 스토어에 나가는 앱에는 `__TT_DEVTOOLS__` 가 결코 켜지지 않으므로 **실사용 신규 고객은 항상 초기화**됩니다.
- **`REAL_SIGNUP134_KEY`(`ttokttok_real_signup_v1`)** — 새로고침·재방문 뒤에도 "이 기기의 고객은 실제 신규 가입 고객"임을 유지해, 시연 환자(김순자 님) 데이터를 고객 화면에서 제외합니다.

## 3. 빈 계정 마감 (최소 보정)

1. **`freshAccount()` 의 `sessions: []`** — 빈 계정에 시드 회차(`defaultSessions()`: 박서준 5회차 8회권, 이하늘 8회차 8회권)가 들어가지 않게 했습니다. (`defaultSessions()` 함수와 `seedAccount()` 는 그대로 — 시드 계약 보존)
2. **계정 밖 시연 환자 데이터 차단** — `realSignup134()`(개발 도구가 아니고 `REAL_SIGNUP134_KEY='1'`)일 때만:
   - `customerJournals134()` — 고객 화면의 일지(`guardianSummaryData`·`guardianHomePlan`·`weeklyReportData`·`latestSharedJournal`·`customerReevalAlerts`·`__ttokttokModel.guardianSummary`·`TT_HOME103.wallet`)는 **가입한 고객 이름과 맞는 일지만** 씁니다. → 새 고객은 0건 → 홈 "최근 4주 방문 0회", 기록 "최근 방문 일지" 숨김.
   - v81 평가지: 고객 카드(`#as81GuardianCard`)와 내 정보 배지(`#mpRec100State`)·기록 시트(`#mpAssessRow81`)를 **고객 이름 기준**으로 → 새 고객은 평가 기록 0건(카드 숨김 · `0회 · 서명 전` · "아직 평가 기록이 없어요").
   - v60 재활 목표 카드(`#goalCard`): 고객 이름 기준 → 새 고객은 목표 0개(카드 숨김).
   - `syncChartCard134()` — 기록>평가 비교의 `회차별 변화` 카드(정적 시연 수치 `chartConf`)는 고객의 일지가 있을 때만 보이고, 없으면 숨김.
3. **즉시 다시 그리기** — 초기화 직후 `renderReviews()`(기록>후기 목록·계정 시트 후기), `renderJournalV20()`(오늘 카드·주간 리포트·목표·최근 일지), `renderPasses()`, `syncChartCard134()`, `__ttokttokV81.render()` 를 불러, 부팅 때 시드로 그려 둔 화면이 남지 않게 했습니다.
4. **숨긴 카드의 빈 껍데기 정리** — `#journalLatestBody`·`#goalCardBody`·`#todayMeta`·`#todayTime`·`#as81GuardianCard` 는 숨김과 함께 비웁니다(시드 글자가 DOM 에 남지 않게).
5. **예약 내역 건수 잔상** — `renderAccount()` 의 빈 예약 분기에서 `#bookingCount101`(시드 시절 "3건")을 비우고 `#acctEmpty101`("이 기간에 예약이 없어요")을 숨깁니다.
6. **최근 회차 빈 안내** — `renderJournalRail89()` 의 빈 안내 문장이 `.rail88 > *` 규칙(300px 흰 카드)에 걸려 빈 상자로 보이던 것을, 인라인 스타일(`width:auto;background:none;border:0;box-shadow:none;overflow:visible`)로 **글자만** 보이게 했습니다(**CSS 추가 0자**).

## 4. 기존 계약 영향 — 없음(검증으로 확인)

- **시드 데이터 자체는 한 글자도 바꾸지 않았습니다**: `seedAccount()`·`defaultSessions()`·`TT-261021-7302`·`박서준 선생님`·`8회권 5회`·`서울 강남구 대치동` 그대로. 시드 예약 정리는 v133 §2 와 같이 **보류**입니다(73개 파일·159회 계약).
- **v133 카드 정렬 규칙**(`t90-i:last-child` · `첫 빈자리`) · v132 시작 화면 수납 · v131 11px 바닥·1명 모드 · v128 토스 블루 · v129 PC 헤더 64px · v130 전화번호 nowrap 그대로.
- **계약 갱신은 버전 표기뿐** — `tests/app*.test.js` 80파일의 `v133` → `v134`(기존 관례), `tests/qa_gate.py` 스위트 목록에 `app.v134.test.js` 추가.
- 실제로 확인한 스위트: `app.v61`(가입 흐름) 62/0 · `app.v79` 65/0 · `app.v98` 57/0 · `app.v81` 69/0 · `app.v87` 101/0 · `app.v89` 32/0 · `app.v90` 42/0 · `app.v60` 100/0 · `app.v70` 30/0 · `app.v82` 69/0 · `app.v125` 57/0 · `app.v124` 57/0 · `app.v126` 33/0 · `app.v127` 48/0 · `app.v128` 40/0 · `app.v123` 51/0 · `app.v122` 48/0 · `app.v121` 26/0 · `app.v120` 30/0 · `app.v118` 60/0 · `app.v116` 73/0 · `app.v117` 67/0 · `app.v111` 27/0 · `app.v112` 39/0 · `app.v104` 31/0 · `app.v133` 38/0 · `app.v132` 52/0 · `app.v131` 57/0 · `app.v130` 27/0 · `app.v46` 87/0 · `app.test.js` PART 1~4 1,186/0.

## 5. 실화면 캡처 (Playwright, `__TT_DEVTOOLS__`·`?auth=demo` 없이 실제 가입 흐름)

`downloads/v134-shot/` — OTP·intake 서버만 가짜 응답으로 막고 **시작하기 → 010-9999-8888 → 인증 123456 → 이름 김신규 → 전체 동의하고 시작**을 실제로 눌러 가입한 직후 화면입니다(가로 넘침 0 · JS 오류 0 · 시드 문구 0건, **13컷**).

| 파일 | 화면 | 확인 |
|---|---|---|
| `v134_390_01_home.png` | 390×844 홈 | 히어로·"방문 재활 예약하기"·다음 방문 **0건**("예약 전이에요"+"방문 추가")·보유 회차권 **0회**("아직 없어요 · 첫 방문 평가는 무료")·토스트 "김신규 님, 가입을 마쳤어요." |
| `v134_390_02_booking.png` | 390 예약 탭 | 달력만, "이 날은 예약이 없어요." · 방문 예약하기 CTA |
| `v134_390_03_journal.png` | 390 기록(요약) | 예정된 방문이 없어요·김신규 님 "아직 방문 기록이 없어요"·최근 회차 **기록 없음**·이번 주 방문 **0회** |
| `v134_390_06_journal_record.png` | 390 기록>회차 기록 | 회복 타임라인 최근 0건("아직 방문 기록이 없어요")·완료된 방문 후기 빈 상태 — 김순자 님·박서준 선생님 0건 |
| `v134_390_07_journal_assess.png` | 390 기록>평가 비교 | 시드 평가지·재활 목표·회차별 변화 차트 숨김 — "고객 공유 리포트"만 |
| `v134_390_04_mypage.png` | 390 내 정보 | 김신규·보유 회차권 0회·적립 0P·이용내역 0회·주소 등록 안내·평가·동의 기록 **0회 · 서명 전**·똑똑쌤 v134 |
| `v134_390_05_account_sheet.png` | 390 내 예약·회차권 시트 | 보유 회차권 0(빈 상태)·예약 내역 빈 상태(건수 배지 없음)·후기 빈 상태 — 옛 "3건" 잔상 0 |
| `v134_1280_01_home.png` / `v134_1280_05_home_full.png` | 1280×800 홈(뷰포트·전체) | PC 2단: 히어로 + 다음 방문 0건·방문 추가·보유 회차권 0회 |
| `v134_1280_02_booking.png` | 1280 예약 탭 | 달력 + "이 날은 예약이 없어요." |
| `v134_1280_03_journal.png` | 1280 기록(요약) | 최근 회차 "기록 없음" + "아직 완료된 방문이 없어요."(흰 상자 아닌 글자만) |
| `v134_1280_04_mypage.png` | 1280 내 정보 | 0회·0P·0회·평가 0회 · 서명 전 |
| `v134_1280_05_account_sheet.png` | 1280 내 예약·회차권 시트 | 빈 상태 3종 |

- 추가 확인: **새로고침 뒤에도** 같은 빈 화면 유지(계정 김신규·예약 0·회차권 0·기록 3구역 모두 시드 0건).
- 기록 탭의 **시점 전환(선생님 시점/고객 관점)·구역 3개(요약/회차 기록/평가 비교)** 전환에서도 보이는 글자에 `박서준`·`김순자`·`TT-261021-7302`·`8회권` 이 0건임을 Playwright 로 확인했습니다.

## 6. 버전·테스트

- 버전 표기: `meta[name="app-version"]` v134, 마이페이지 푸터 `#mpVer121` v134, 설정 시트 `#setVer98` v134.
- 신규 `tests/app.v134.test.js` (**66항목**)
  - A1~A5 버전(v134 · 화면에 옛 표기 없음)
  - B1~B8 CSS 예산(≤558,000 · 여유 ≥20,000 · `@media` ≤180 · 빈 미디어 없음) · **v134 는 새 CSS 0(v133 과 같은 537,021자)** · v133 정렬 규칙·v132 수납·v131/v128/v129/v130 계약 유지
  - C1~C9 분기 설계(정적): `bootStoredAccount134`/`accountFromSeed134` · `freshAfterSignup134 = !existing && accountFromSeed134 && !devTools134()` · 초기화 블록 · `freshAccount()` 의 `sessions: []` · 시드 불변 · `#bookingCount101`/`#acctEmpty101` 비움 · 최근 회차 빈 안내 인라인 스타일 · `realSignup134()`/`customerJournals134()` · 오늘/최근 일지/목표/평가지 고객 이름 기준
  - D1~D24 jsdom **실제 신규 가입**(devtools 없음, 가짜 OTP 서버): 가입 전 시드 계약 확인 → 가입 완료 → 계정 0·저장소 시드 0 → 홈/예약/기록(요약·회차 기록·평가 비교)/내 정보(+내 예약·회차권 시트)에서 시드 0건·빈 상태 문구·CTA 확인 · JS 오류 0
  - E1~E10 기존 계약 보존: devtools 가입(시드 유지) · 기존 회원(`existing=true`) · 저장 계정이 있던 기기 · `?fresh=1` · 시드 데모 계정(`TT-261021-7302`·`박서준 선생님`·`8회권 5회`·시드 회차 2건)
  - F1~F7 정책 불변(가격·환불·dry_run·단일 파일·첫 방문 평가 무료·수케어 없음·비교하기 없음·고객센터 번호·qa_gate 등록·DESIGN-v134 기록)

## 7. 검증 (최종 빌드 기준)

| 검사 | 결과 |
|---|---|
| jsdom `app.v134.test.js` (node20) | **66 통과 / 0 실패** |
| jsdom `app.v133.test.js` | **38 통과 / 0 실패** |
| jsdom `app.v132.test.js` | **52 통과 / 0 실패** |
| jsdom `app.v131.test.js` | **57 통과 / 0 실패** |
| jsdom `app.v130.test.js` | **27 통과 / 0 실패** |
| jsdom `app.v61.test.js` (가입 흐름) | **62 통과 / 0 실패** |
| jsdom `app.v46.test.js` | **87 통과 / 0 실패** |
| jsdom `app.test.js` PART 1~4 (node20, `--max-old-space-size=1400`) | **1,186 통과 / 0 실패** (337·310·286·253) |
| jsdom 영향 스위트(위 §4 목록) | 전부 0 실패 (v61·v79·v98·v81·v87·v89·v90·v60·v70·v82·v123~v128·v116~v122 등) |
| `qa_v24.py` QA_PART 1~8 | **1,261 통과 / 0 실패** (250·135·94·172·172·94·172·172) |
| 대비 `contrast_v45.py` 4폭(375·390·768·1280) | 4폭 모두 **본문 위반 0 · UI 경계 <3:1 0건** |
| `skel_fit_v65.py` | **240 통과 / 0 실패** |
| `print_align_v50.py` + `print_pdf_v51.py` | **82 통과 / 0 실패** · **108 통과 / 0 실패** |
| `format_scan_v51.py --gate` | 화면 37곳 · 글자 노드 1,545개 · **어긋난 표기 0건** |
| Chromium E2E `base,v17,v18` | **461 통과 / 0 실패** |
| Chromium E2E `v66` (가입·OTP 화면) | **74 통과 / 0 실패** |
| Chromium E2E `v29,v40` (시드 예약·시드 불변) | **96 통과 / 0 실패** |
| v134 실화면 캡처 13컷(390·1280) | 전부 가로 넘침 0 · JS 오류 0 · 시드 문구 0건 |
| CSS 예산 | **537,021자**(v133 과 동일, **+0자**) · 상한 558,000 · **여유 20,979** · `@media` 178 · 중괄호 5,731/5,731 |
| index.html | **2,803,775B** (v133 2,799,353B → +4,422B) · 2,553,008자 |

> node 실행은 `/workspace/.tools/node20/bin/node`(v20.19.1). 모든 실행은 포그라운드 `timeout`(백그라운드 `nohup`·대기 루프 없음). `app.test.js` PART 2 는 결과 줄(RESULT: 310 passed, 0 failed)을 다 찍은 뒤 프로세스가 남아 timeout(124)으로 끝났습니다(통과 수·실패 0 은 로그로 확인).

## 8. 산출물

- `DESIGN-v134.md` (이 문서)
- `tests/app.v134.test.js` (66항목) · `tests/qa_gate.py`(스위트 추가) · `tests/app*.test.js` 버전 갱신 80파일
- `downloads/v134-shot/` — **13컷** (위 §5 표)
- 작업 기록(참고, 커밋 제외): `tmp/v134_probe.js` · `tmp/v134_probe2.js` · `tmp/v134_probe3.js` · `tmp/v134_probe4.js` · `tmp/v134_capture.py` · `tmp/v134_hidden_check.py` · `tmp/v134_journal_tabs.py` · `tmp/v134_*.log` · `tmp/app.template.v133.bak` · `tmp/index.v133.bak`

## 9. 남은 확인 사항

1. **라이브 반영** — 토스 카드사 심사 완료 뒤 `gh-pages` 를 v116 → v134 로 올릴지 (이번에도 손대지 않음).
2. **기기 공용 시연 저장소(계정 밖)** — 이번 판은 고객 화면에 보이는 `김순자 님` 시연 일지·평가지·목표·차트만 막았습니다. 아래는 아직 기기에 시드 그대로 있고, "남은 확인 사항"으로 둡니다(각각 v10·v87 테스트 계약이 묶여 있어 이번 범위 밖):
   - 알림함(`seedNotifs`, 6건) — 내 정보 벨 배지 "6"
   - 쿠폰함(`couponStore` 시드, 2장) — 내 정보 "쿠폰함 2"
   - 평가지 시드 저장소(`ttokttok_assess_v1`)·목표 시드(`goalStore`) 자체는 남아 있음(새 고객 화면에는 노출 0)
   - 기록>회차 기록의 "일지 쓰기" 하위 탭 정적 폼(오늘의 운동·통증 3/10) — 가입 직후엔 시연 값
3. **시드 예약 정리(보류)** — `TT-261021-7302`·박서준 선생님 시드 예약 자체와 그 계약(73파일·159회)은 v133 과 같이 보류.
4. **v129 C3(기존 실패)** — `scrollbar-gutter:stable` 개수가 2라 "1개"를 기대하는 `app.v129.test.js` C3 가 실패합니다. v133 빌드(`tmp/index.v133.bak`)에도 2개로 **이번 판 이전부터 있던 실패**이며 v134 변경과 무관합니다(이번 판에서 손대지 않음).
5. **CSS 여유 20,979자** — 이번 판은 CSS 추가 0자. 다음 버전에서 CSS를 더하기 전에 주석·줄바꿈 정리부터 해야 합니다.
6. **알림 실발송** — 중계 서버는 여전히 `dry_run`.

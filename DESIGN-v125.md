# 똑똑쌤 v125 — 무료 방문 평가 휴대폰 번호 1회 제한 · PC 선생님 1명 화면 정돈 · 모바일 미세 마감 (2026-12-18)

> v124(`main` `26557f9`)에 이어 `main` 브랜치에서만 작업·커밋했습니다.
> **`gh-pages`(라이브 v116)는 수정·푸시하지 않았습니다** — 토스페이먼츠 카드사 심사(`SB_glcariprv4`)가 끝날 때까지 라이브는 v116 그대로입니다.
> 가격(회당 90,000원 VAT 포함 · 첫 방문 평가 무료 · 10회권 900,000원 · 보호자 5% 45,000P)·수수료·환불 정책(24시간 전 100% / 이내 50%)·
> `dry_run`·단일 파일 구조(`src/app.template.html` → `index.html`)·결제 3단계 기본 선택 `첫 방문 평가 무료(0원)`(미사용 계정)는 그대로입니다.

## 1. 첫 방문 무료 평가 — 휴대폰 번호 기준 1회 제한 (서버 v2.5 + 앱)

대표님이 12/18 19:17 `"첫방문 평가 무료는 한번만 사용되게 한거지?"`라고 확인하셨습니다. 기존 `hasUsedFreeAssessment`는 이 기기 계정 상태만 보았기 때문에 재가입·다른 기기·다른 계정으로 같은 번호가 무료 평가를 또 신청할 수 있었습니다.

### 국내 서버 `relay.py` **v2.5** (iwinv `49.247.132.133`, `solapi-relay.service`)
- 배포: 백업 `/opt/solapi/relay.py.bak-v24-20261218` → `py_compile` → `install -o root -g root -m 644` → `systemctl restart solapi-relay` → `/health` 200 `version: "2.5"` 확인. `ttokttok-notify`·`ttokttok-kakao` active 유지, 운영 접수 행 수 변화 없음(bookings 2·teachers 0).
- **`POST /api/intake/eval-check {phone}`** — 번호를 정규화(`+82`·하이픈 허용)해 저장·개인정보 없이 `{ok, used, remaining, limit:1, phoneMask, usedAt}`만 반환.
- **`POST /api/intake/booking`** — 무료 평가 요청(`passId:"eval"` 또는 `passName`이 `무료 평가`·`방문 평가`·`평가권`)일 때 같은 번호의 살아 있는 무료 평가 예약(상태가 `canceled`·`no_show`가 아닌 모든 상태: received·contacted·assigned·confirmed·rescheduled·done·completed)이 있으면 **409 `free_eval_used`** + 사유 `message` + `nextPassId:"p1"` + `usedAt`을 반환하고 저장하지 않음. 확인·저장은 같은 잠금 안에서 동시 신청도 막음. 유료 예약은 그대로 200.
- 예약 행에 `passId`·`amount`를 함께 저장(기존 행은 `passName`으로 판별하는 레거시 호환 유지). 취소·노쇼 뒤에는 다시 무료 평가 허용.
- **`POST /api/intake/mine`** — 응답에 `freeEvalUsed`·`freeEvalUsedAt`을 추가(다른 기기·재가입으로 로그인했을 때 앱이 바로 반영).
- 격리 테스트 `tests/isolated_test_v25.py` **50/50 PASS** — 첫 eval 200 · 두 번째 409(사유·`nextPassId`) · 409 때 행 증가 0 · 같은 번호 유료 200 · 다른 번호 200 · 전화 표기 정규화 · `mine freeEvalUsed` · 접수/확정/완료 409 · 취소/노쇼 뒤 200 · `passId` 없는 레거시 차단 · 본인 취소 API 뒤 재사용 · v2.4 회귀(상태 변경·본인 조회/변경·탈퇴·CORS).
- 외부 HTTPS 스모크: `/health` 200 `2.5`, `/api/intake/eval-check` 200 `used:false`(미사용 더미 번호 `01000000000`, 저장 없음).

### 앱 `src/app.template.html`
- `hasUsedFreeAssessment`가 계정의 `freeEvalUsed`(서버 확인 플래그)를 함께 봅니다. `freeAssessmentOpen()`·`defaultBookingPass()`·예약 3단계·결제 버튼 문구가 같은 판정을 그대로 씁니다.
- `TT_INTAKE.checkEval(phone)` → `/api/intake/eval-check`. 시연(`?auth=demo`·개발 도구·`?test=1`)과 jsdom에서는 **서버를 부르지 않습니다**(`freeEvalRemoteSkip125`). 테스트가 `window.__ttIntakeForceLive = true`로 강제할 때만 호출.
- **확인 시점 세 곳**
  1. 3단계에 들어올 때(번호가 이미 있으면) / 연락처 입력을 마치고 벗어날 때(`blur`·`change`) 확인.
  2. 결제 버튼(`#payBtn`·하단 바)을 누를 때 무료 평가면 한 번 더 확인(캐시 무시, `force`).
  3. 그래도 다른 기기에서 먼저 쓴 경합(제출 후 서버 409)이면 `revertFreeEvalBooking125` — 방금 만든 이 기기의 무료 예약·영수증을 되돌리고 완료 화면을 닫아 3단계로 돌아옴.
- 이미 쓴 번호면 `applyFreeEvalUsed125`: 무료 평가 선택지를 목록에서 빼고 **1회권(90,000원)을 선택한 상태**로 바꾸며, 3단계 상단 노란 안내 배너(`#freeEvalUsedBanner`)와 토스트 `"무료 방문 평가는 번호당 1회예요. 1회권(90,000원)으로 안내할게요."`를 보여 줍니다.
- 서버 접수 payload에 `passId`·`amount` 추가. `__ttIntakeSync120`은 `items`가 비어도 `freeEvalUsed`를 반영하며, 다른 기기에서 쓴 번호로 무료 평가가 열려 있으면 1회권으로 전환합니다.
- 앱에서 무료 평가 예약을 취소(`cancelBookingNow`)하면 `freeEvalUsed`를 비워 서버의 취소 상태와 맞춥니다(관리자 취소·노쇼는 `mine` 동기화로 반영).
- 검증 훅: `window.__ttokttokFreeEval125 = { used, at, pass, reverted? }`, `__ttokttokIntake80api.checkEval`.

## 2. PC(1280px) 선생님 화면 — 선생님 1명일 때 구조 정돈

v124 캡처의 ① 상단 추천 레일 1명 + 아래 목록 같은 1명 반복, ② `"선생님을 고르면 프로필이 여기에 열려요"` 빈 점선 박스가 목록을 아래로 밀던 문제를 고쳤습니다.

- `TT_PICK89.render`: 추천이 **1명 이하**면 `#teacherPick88` 레일을 접습니다(`hidden`). 목록 카드 DOM은 그대로라 기존 검증·문구는 유지.
- `syncSoloMode125(rows)`: 보여 주는 결과가 정확히 **1명**이면 `#teacherMainCol.is-solo125` —
  - 빈 점선 안내 `#teacherPaneEmpty`와 `#teacherKbdHint`(카드 이동 안내)를 계산상 숨김.
  - PC(≥1280)에서는 그 선생님 프로필 열 `#teacherPane`을 **자동으로 열어** 카드와 나란히 둠(카드의 `예약` CTA + 오른쪽 상세 프로필이 첫 화면에 함께 보임).
  - 스켈레톤 단계부터 같은 1명 모양을 적용해 목록이 밀리지 않음(`skel_fit_v65` 240/0).
  - 사용자가 `닫기`를 누르면 그 결과에서는 다시 자동으로 열지 않음. 필터를 풀거나 다른 결과로 바뀌면 자동으로 연 열은 닫고 원래(여러 명) 동작으로 돌아감.
- **여러 명(개발 도구 14명)**: 추천 레일 표시 · 빈 안내 문구 · 처음엔 상세 열 닫힘 · 카드를 누르면 상세 열이 열림 — 기존 그대로(v125 테스트 D1~D5).
- CSS: `#teacherMainCol.is-solo125>#teacherPaneEmpty`, `#teacherMainCol.is-solo125 #teacherKbdHint`, `#teacherMainCol.is-solo125 #teacherList` 규칙 추가(새 `@media` 없음, `@media` 180개 유지).

## 3. 모바일(390px) 미세 마감 2곳

1. **일지 요약 — 환자 카드 메타 줄바꿈**: `12.21 (월) · 10:30 · 박서준 선생님 · 서울` / `강남구 대치동`처럼 지역 이름이 쪼개지던 줄을 조각별 `<span class="nw">`로 바꿔 `12.21 (월) · 10:30 · 박서준 선생님` / `서울 강남구 대치동`으로 정리.
2. **일지 「최근 회차」 머리 간격**: `.jr89-head span`과 추가된 `.f106-t`가 둘 다 `margin-left:auto`를 가져 `최근 2회`가 가운데로 떠 있던 것을 `.jr89-head .f106-t{margin-left:0}`으로 고쳐 `최근 회차` 왼쪽 · `최근 2회`와 `펼치기` 오른쪽에 붙게 정리.

## 4. 검증 (모두 최종 빌드 기준 0 failed)

| 검사 | 결과 |
|---|---|
| jsdom `app.test.js` (4묶음) | **1,185 통과 / 0 실패** (336·310·286·253) |
| jsdom 스위트 73개(v32~v125, 신규 v125 포함) | **73/73 통과 / 0 실패** (v125 57항목) |
| Chromium E2E (`qa_gate` 35묶음 + 별도 v117·v118) | **전 묶음 0 failed** (v117·v118 52 passed) |
| `qa_v24.py` QA_PART 1~8 | **1,261 통과 / 0 실패** (250·135·94·172·172·94·172·172) |
| 대비 `contrast_v45.py` 375·768·1024·1280 | 본문 위반 **0** (UI 경계 <3:1 1건은 기존 `input` 경계) |
| `skel_fit_v65.py` | **240 통과 / 0 실패** |
| `print_align_v50.py` + `print_pdf_v51.py` | **0 실패** (PDF 108/108) |
| `format_scan_v51.py --gate` | 어긋난 표기 **0건** |
| 서버 `isolated_test_v25.py` | **50/50 PASS** + 외부 `/health` v2.5 |

## 5. 산출물

- `tests/app.v125.test.js` (57항목) — 버전·CSS 예산·1명 화면 정적/동적·시연 스킵·번호 입력 확인 전환·제출 직전 확인·409 되돌림·정상 무료 접수·정책 불변.
- `tests/_cap_v125.py` — 390·1280 실화면 캡처 → `downloads/v125-shot/` (19장 + 무료 평가 전환 확인 2장 = 21장).
- `tests/_cap_v125_freeeval.py` — 서버 `used:true` 모의 응답으로 배너·1회권 전환 화면 캡처.
- 캡처: `downloads/v125-shot/v125_01_home_390.png` … `v125_20_1280_offline.png`, `v125_21_freeeval_switch_390.png`, `v125_22_freeeval_switch_1280.png`.
- 서버: `work/ttokttok-launch/otp-relay/relay.py` v2.5 · `tests/isolated_test_v25.py` · `README.md` §9.

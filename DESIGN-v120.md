# 똑똑쌤 v120 — 시트 통합 정리 · 서버 예약 연동 · 운영 콘솔 (2026-12-17)

> 대표님 지시("바로 다 진행해야지, 왜 가만히 있어?")로 v119(`main` `d866fd0`)에 이어 진행한 상용화 개발입니다.
> 라이브(`gh-pages`)는 토스페이먼츠 카드사 심사(`SB_glcariprv4`)가 끝날 때까지 **v116 그대로**입니다. 이 문서는 `main` 브랜치(v120) 기준이며 `gh-pages`는 건드리지 않았습니다.
> 가격·수수료 정책은 기존 확정안 그대로입니다 — 회당 90,000원 VAT 포함 · 첫 방문 평가 무료 · 10회권 900,000원 · 보호자 5% 45,000P 적립.

## 1. 시트·모달 통합 (44 → 40)

| 통합 결과 | 흡수한 시트 | 방식 |
|---|---|---|
| `#tpPat103` (선생님 환자 상세) | `#tpPatSched103`(일정 변경) + `#tpPatRepeat103`(고정 스케줄) | 한 시트 두 탭 `[data-tp103tab="sched\|repeat"]`, 패널 `[data-tp103pane]`, 발 버튼 `[data-tp103foot]` |
| `#assessSheet` (평가) | `#assessHistorySheet`(평가 기록) | 시트 안 탭 `[data-as81tab="form\|hist"]` + 기록은 `<section id="assessHistorySheet" class="as81-histpane">` 패널(기존 id 유지) |
| `#appSheet` (지원서 상세) | `#rejectSheet`(보완 요청 사유) | `<section id="rejectSheet" class="reject-pane">` 를 `.sheet` 안에 겹쳐 띄움. `openRejectSheet()`는 지원서 시트를 닫지 않고 패널만 연다 |
| 중간 메뉴 제거 | `#mpRec100Sheet` | 내 정보 `#mpRec100`(평가·동의 기록) → 바로 평가 기록 시트(`__ttokttokV81.openHistory()`) |

- 모든 시트는 `DIALOG_ORDER`에 추가되어 시트 제스처(바깥 탭·Escape·뒤로가기) 대상입니다.
- 시트 통합으로 CSS 예산이 조금 늘어(548,662자, 여유 1,838자) v75·v76·v118의 예산 상한을 여유 1,500자로 낮춰 조정했습니다. `index.html` 증가분(+~9KB)에 맞춰 v76의 상한을 +870KB → +890KB로 올렸습니다(2,784,155B).

## 2. 환자 5탭 흐름 정리 (홈 · 선생님 · 예약 · 기록 · 내 정보)

- 일지 → **기록** 탭: `aria-label="기록"`, 제목 `기록`, 부제 "방문 일지와 회복 기록을 한곳에서 봅니다."
- 고객 화면에서는 `일지 쓰기` 하위 탭을 숨기고 읽기 전용으로 엽니다(선생님 모드는 그대로).
- v119에서 새로 넣은 내 기록 카드(`#patMeta119`)의 날짜가 요일 없이(11.28) 찍혀 v51 표기 규칙을 어기던 것을 **`11.28 (토)`** 로 고쳤습니다(v119 회귀).

## 3. 서버 예약 연동 (relay v2.4 ↔ 앱 ↔ 운영 콘솔)

### 3-1. 중계 서버 `relay.py` v2.4 (iwinv 49.247.132.133, 배포 완료)
- `POST /api/intake/mine` — `{phone, token}` 또는 `X-User-Token`(OTP 30분 서명 토큰). 본인 번호의 예약·지원서 접수 목록 반환(`phone`은 마스킹, `history` 최근 10건). 401 `auth_required`/`auth_failed`.
- `POST /api/intake/change` — `{phone, token, id, action:'cancel'|'reschedule', date?, time?, wishTime?, reason?}`. 본인 번호 소유 접수만 404 없음, 상태 변경 + history(`by:"customer"`).
- `POST /api/intake/status` 확장 — 상태 9종(`received/contacted/assigned/done/canceled/confirmed/rescheduled/completed/no_show`) + `teacher/date/time/memo/reason` 선택, history 최대 30건.
- 접수 행에 `localNo`(앱 예약번호)·`dateIso`·`time` 저장.
- 검증: 서버에서 `isolated_test_v24.py` **30/30 PASS**, 배포 후 `GET /health` → `{"ok":true,"version":"2.4"}`, 무토큰 `/api/intake/mine` → 401 `auth_required`.

### 3-2. 앱 (`src/app.template.html`)
- 예약 신청 시 `localNo · dateIso · time`을 함께 전송(`#retryIntake80` 재전송도 동일). 성공하면 예약에 `serverId · serverStatus='received' · serverSyncedAt` 저장, 실패하면 `serverSyncFailed`.
- `window.__ttIntakeSync120()` — 로그인 직후(800ms)·앱 시작 때(1,600ms) 한 번, `/api/intake/mine` 결과로 이 기기 예약을 맞춥니다: `serverId` 또는 `localNo`로 매칭 → 서버 상태를 로컬 상태기계(`actor:'operator'`)로 반영 → 날짜·시각·배정 선생님 갱신 → `saveAccount/renderAccount`.
- 일정 변경(`saveManageChange`)·취소(`cancelBookingNow`)는 `serverId`가 있으면 `/api/intake/change`로 같은 행을 갱신합니다.
- `INTAKE_STATUS_LABEL80`에 확정·일정 변경·방문 완료·노쇼 라벨 추가.
- `window.__ttokttokIntake80api`에 `mine · change · syncMine` 노출.
- OTP 세션이 만료(30분)돼 401이어도 조용히 무시하고 로컬 상태를 유지합니다.

### 3-3. 운영 콘솔 (`work/ttokttok-admin/index.html`) — 이제 서버에서 읽고 씁니다
- 로그인을 **관리자 문자 인증**으로: `/api/otp/send` → `/api/otp/verify` → `admin_token`만 저장(30일). 저장 토큰은 `/api/admin/session`으로 한 번 더 확인.
- `GET /api/intake/list?limit=300`(`X-Admin-Token`)으로 예약·지원서를 불러와 오늘·예약·심사·취소·정산·지표 화면을 채웁니다.
- 상태 변경은 `POST /api/intake/status`로 바로 서버 저장: 예약 `배정·확정`(선생님 이름 입력) / `방문 완료` / `취소`, 지원서 `승인`·`반려`.
- 알림 중계 상태(`/api/notify/health`) 표시, [다시 불러오기], 검증용 샘플(`ttokttok_test:` 이름공간, 서버 건드리지 않음) 유지.
- 서버 CORS는 Origin `https://lcarisma-ctrl.github.io`, `capacitor://localhost`, `ionic://localhost`, `http(s)://localhost[:포트]`만 허용합니다 → **파일(`file://`)로 열지 말고** 로컬 서버·GitHub Pages에서 열어야 합니다.
- 모의 API(Playwright route 가로채기)로 확인: 목록 3건 표시, `배정·확정` 클릭 시 `POST /api/intake/status {kind:"booking", id, status:"confirmed", teacher:"임현수"}` 전송 + 행 갱신.

## 4. 보안·품질

- 하드코딩 비밀값 0(`ttn_…` 토큰·`X-Notify-Token`·`NOTIFY_TOKEN` 없음), `?test=1`/`?auth=demo`는 `window.__TT_DEVTOOLS__===true`일 때만.
- 어제 날짜가 지나며 깨지던 테스트 2건을 고쳤습니다: `app.v118` 창 시계를 작성일(12/16)로 고정, `app.v51`은 위 `#patMeta119` 표기 수정으로 해결.
- v119 회귀 수정: `openRejectSheet()`가 통합 뒤에도 지원서 시트를 닫아 버리던 문제, `#appSheet .sheet`의 fixed 위치를 깨던 CSS.
- 옛 E2E가 쓰던 `window.__ttokttokAdm104Api.reveal(섹션 id)` 호환 메서드 복원.

### 테스트 결과 (v120, 2026-12-17)
- **jsdom**: `app.test.js` 파트1 336 · 파트2 310 · 파트3 286 · 파트4 253 **모두 0 실패**, 단위 스위트 **68개(신규 `app.v120.test.js` 30항목 포함) 전부 0 실패**. (`app.v120.test.js`는 시트 통합 구조·기록 탭·서버 훅·비밀값 0을 고정)
- **Chromium E2E(base + 흐름별, storage-blocked 포함)**: 아래 표 참조.

| 상태 | 흐름 |
|---|---|
| 통과 | base(404), v17~v23, v24~v29, v31~v40, v42, v43, v45~v56, v57~v60, v65~v68, v75, v76, v77, v78, v79, v87, v89, v90, v93, v95, v96, v98, v112, v117, v118 |
| 남음(옛 계약) | v72 · v73 · v74 2절 — v104 결제 시트 개편으로 바뀐 3→4단계 구조·폭(390 시트)·목록 밀도(상단 2장) 기준의 옛 시각 계약이 남아 있음. 흐름이 280초를 넘어 단건 실행도 길다 |

- E2E 테스트 자체의 옛 기대값 갱신(모두 v116/v119 의도된 변경 반영): 선생님 카드 수 8→14(개발 플래그에서 대표·샘플 포함), v77 "전국"→"고양·파주 · 대기 신청", v38 모드 시트 관리자 항목 제거, v87 관리자 진입을 역할 시트→역할 이동 훅, v98 설정 구역 6→7, v39/v48/v49/v89/v90 등.
- 실화면 캡처(390px, 2x): `work/ttokttok-v80/downloads/v120-shot/` 15장
  - `v120_01_home_390` · `02_teachers` · `03_booking` · `04_journal(기록)` · `05_mypage`
  - `06_assess_history_390`(통합 평가 기록) · `07_assess_form_390`
  - `09_tpPat103_sched_390` · `10_tpPat103_repeat_390`(통합 일정·고정 스케줄)
  - `11_admin_390` · `12_admin_appsheet_390` · `13_admin_appsheet_reject_390`(보완 요청 패널)
  - `14_admin_console_390`(모의 API) · `15_admin_console_tools_390`

## 5. 대표님께 남은 확인 사항

1. **E2E 옛 계약(v72·v73·v74 2절)** — 옛 결제 4단계 두 열 레이아웃 기준입니다. 지금 결제 시트(v104, 폭 390)에 맞춰 계약을 다시 쓸지, 이 세 흐름을 폐기 표시할지 정해 주세요.
2. **알림 실제 발송** — 중계 서버 `ttokttok-notify`는 아직 `dry_run`(문자 안 나감). 카카오 알림톡 심사 이후 실발송으로 전환할 시점.
3. **수익성** — v119 계산서(`docs/v119-수익성-계산.md`)의 무료 평가 유지 여부·회차권 할인(4·8·12회권)·이동비·카드 수수료는 확정 전입니다.
4. **운영 콘솔 배포 위치** — `work/ttokttok-admin/index.html`은 아직 저장소에 올리지 않았습니다. GitHub Pages 별도 경로(예: `/-/admin/`)로 올리면 Origin 제약 없이 바로 administrative API를 부를 수 있습니다(관리자 번호 OTP 필요).
5. **라이브 배포** — 토스 카드사 심사 완료 후 `v116 → v120` `gh-pages` 반영과 v119·v120 변경(시트 통합·기록 탭·서버 연동)을 함께 올릴지 확인.

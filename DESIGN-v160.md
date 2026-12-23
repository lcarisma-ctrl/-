# 똑똑쌤 v160 — v158 누락 기능 P0 전수 이관 · 홈 히어로 교체 · 역할 이동(환자↔선생님↔관리자)

기준: `main` v159(`f8d90d2`) → v160. 라이브 `origin/gh-pages`는 이 작업에서 **건드리지 않았다**(완료 보고 후 메인에서 배포).
기존 `backup/v158-main`(`0969e57`)·`ops.html` v158 기능·실결제 설정(`mode:'live'`, `p1`/`p10`)·`relay.py` v2.6 무수정.
전수 대조표: `GAP-v158-vs-v159.md` (144항목 · v159 기준 ✅59/🟡22/❌63 → v160에서 P0 36 전부 구현 → ✅95).

## 1. 환자 앱 (`src/v3/` → `index.html`) — P0 기능

| 기능 | 내용 | 서버 경로(기존 그대로) |
|---|---|---|
| **일정 변경(reschedule)** | 마이 > 다음 방문 '일정 변경·취소' → 일정 변경하기 → 날짜 10칩·시간 8칸(선생님 가능 요일·마감) → 변경 요청. 성공 시 예약 날짜·시간 갱신, 상태 `requested`(선생님 재확인) | `POST /api/intake/change {phone, token, id, action:'reschedule', date, time, wishTime, reason}` (로그인+serverId 없으면 기기 저장) |
| **예약 취소** | 같은 시트에서 확인 단계(정말 취소할까요?) 후 취소. 이용권으로 잡은 예약이면 차감 1회 복구, 첫 평가면 무료 평가 재사용 | `POST /api/intake/change {action:'cancel', reason:'고객 취소'}` |
| **이용권 사용 예약** | 남은 이용권(잔여>0·유효기간 내) 있으면 예약 1단계에 "○○ 사용 · 0원 · 1회 차감" 상품 추가·자동 선택(무료 평가 사용 후). 제출 시 `paymentStatus:'pass'`·`passUseId`, 잔여 1회 차감(`status:'exhausted'`), 취소 시 복구 | `POST /api/intake/booking {passId:'pass', passName:'○○ 사용', …}` |
| **이용권 상세** | 마이 지갑 > 내 이용권: 잔여/총회차·결제일·유효기간·금액·상태·사용 회차·사용한 예약, '이용권으로 예약하기', '결제 내역·영수증' | — |
| **결제 내역** | 마이 > 결제 내역 · 영수증: 유료 예약 카드(상품·금액·일시·수단·상태·주문번호·환불 확인 중) | — |
| **영수증** | 영수증 시트: 영수증 번호/예약번호/결제일시/상품/금액(VAT 포함)/결제 수단(토스페이먼츠·수단)/결제 상태, `receiptUrl` 있으면 '전자 영수증 보기', '5년간 보관' 안내 | — |
| **환불 신청** | 영수증·예약 내역·환불 정책에서 진입. 방문 24시간 기준 정책 문구(100% / 1회 차감 후 / 방문 이후 안내), 사유 입력(5자+) → 대표님 문의함으로 전달, 문의 번호·'환불 확인 중' 표시 | `POST /api/intake/booking {passId:'consult', passName:'전화 문의', field:'환불 신청', symptoms:'[환불 신청] …', localNo, source:'refund'}` |
| **알림 설정** | 예약 알림·선생님 채팅 알림·혜택·이용권 알림 실제 토글(`role="switch"`) → `notifPrefs` 저장·새로고침 유지 | — |
| **알림함** | 실제 상태(예약 요청/확정, 보유 이용권, 자가 측정) + 상시 안내(환불·무료 평가·서비스) + 알림 설정 이동. 꺼진 종류는 내 소식에서 숨김 | — |
| **내 정보 수정** | 이름·보호자 이름/연락처·이메일·기본 방문 주소 저장(`profile`), 예약 2단계 빈 칸 프리필(이름·연락처·주소) | — |
| **내 주소 관리** | 주소 추가(이름·주소)·기본 지정·삭제(`addresses[]`), 예약 2단계에 저장 주소 칩 → 누르면 주소 칸 교체 | — |
| **회원 탈퇴** | 내 정보 > 회원 탈퇴 → 되돌릴 수 없음 안내 → OTP 발송 → 6자리 → 탈퇴. 성공 시 기기 상태·세션·대기 결제·관리자 세션 삭제 + 게스트 홈 | `POST /api/otp/send` → `POST /api/account/delete {phone, code}` |
| **기록 탭 실제 연결** | 실제 예약 이력으로 동적 타임라인(예약 요청 완료·예약 확정/선생님 확인 대기·방문 완료·예약 취소/노쇼·회차 기록 안내·보호자 리포트), 자가 측정 이력(`tools.history` 최근 20건) 표시 | — |
| **자가 측정 이력** | 낙상 위험 체크·30초 의자 일어나기 완료 시 `tools.history`에 기록(라벨·값·시각), 기록 탭·자가 측정 기록 시트에 표시 | — |
| **보호자 리포트** | 실제 값만: 예약 n건·방문 완료 n건·남은 이용권 n회·자가 측정 최근값·완료 방문 목록 → 복사 | — |
| **홈 다음 방문 카드** | 예약(요청/확정) 있으면 홈 상단에 다음 방문 카드(일정·선생님·상태), 누르면 마이 | — |
| **완료 화면 도구** | '캘린더에 추가'(.ics 파일 생성·내려받기), '내용 복사'(클립보드) | — |
| **다시 예약** | 예약 내역의 취소·완료·노쇼 항목에 '다시 예약' → 같은 선생님·상품으로 예약 1단계 채움 | — |
| **예약 내역 액션** | 영수증(유료)·환불 신청·일정 변경·취소(현재 예약)·다시 예약 버튼 | — |
| **이용 안내·안전 안내** | 마이 > 이용 안내(3단계·첫 방문 준비 3가지), 긴급 연락 · 안전 안내(119·낙상 대응·고위험 기준·하지 않는 일) | — |
| **환불·취소 문의** | 취소·환불 정책 시트 → '환불·취소 문의 남기기'(문의 유형 '환불 신청'으로 상담 탭 이동) | — |
| **시안 흔적 제거** | 데스크톱 스테이지 문구("…화면으로 다시 짰어요" 등 제작 메모)를 실제 상품·정책 안내(5탭·가격·환불)로 교체 | — |
| **상담 유형** | 문의 유형에 '환불 신청' 추가 | — |

## 2. 홈 히어로 사진 — `hero_option_3` (대표님 선택)

- 원본 `downloads/hero-candidates/hero_option_3.png`(1344×756) → **660×671 중앙 크롭**(x 350~1010, y 85~756) → Lanczos 리샘플 **700×712 JPEG**(q84·progressive, `assets/hero-home.jpg` 85,847B).
- 크롭 기준: 두 분 얼굴(위 0~25%)과 마주 잡은 손(36~51%)이 카드(350×356)의 위~가운데에 오도록. `img` `width=700 height=712`.
- CSS: `.hero-card img{object-position:center top}`, `.hero-card .shade` 그라데이션 재조정(하단 .95 → 42% .74 → 52% .52 → 63% .14 → 74% 0), 캡션 `bottom:16px`, `h2` 1.4375rem/1.4·`margin:0 0 5px`, `p` 1.5·`margin-bottom:12px`, 버튼 52px.
- 실측(390×844 @2x, 기본): 카드 top 265.5 / h 356 · 배지 top 406(39.5%) · h2 top 432(46.8%) → 얼굴(10~33%) 가림 0, 손(36.5~51.4%) 위~가운데 노출. `'아주 크게'`: 배지 31% · h2 39.3% → 얼굴 가림 0.
- 캡처: `v160_390_01_home.png`(기본) · `v160_390_home_lg.png`(아주 크게) · `v160_1280_15_home_pc.png`.

## 3. 역할 이동 · ops.html 브리지 (대표님 확인 + 추가 지시)

- **환자 앱 OTP 로그인 → 역할 분기** (`src/v3/js/sheets.js`·`core/auth.js`·`app.js`)
  - `/api/otp/verify` 응답의 `admin`/`role`/`admin_token` (그리고 공유 `ttokttok_signup_v1`의 `therapist`·로컬 승인 선생님 프로필)으로 `accountRole()` 판정.
  - `admin`: `ttokttok_admin_session_v1` 저장(ops.html `TT_ADMIN`과 같은 키) → `ops.html#screen=admin` 이동.
  - `teacher`: `ttokttok_signup_v1.role='therapist'` 저장 → `ops.html#screen=tp-home` 이동.
  - `customer`: 기존과 동일(로그인 후 마이).
- **마이 역할 버튼**: 로그인 상태가 관리자면 '관리자 콘솔로 가기'(→`ops.html#screen=admin`), 선생님이면 '선생님 홈으로 가기'(→`ops.html#screen=tp-home`), 아니면 '선생님 로그인 · 업무 화면'(→`ops.html`).
- **ops.html → 환자 화면 복귀**: 게이트(`data-ops-to-patient="gate"` '환자 화면(똑똑쌤 홈)으로 가기 ›'), 지원 화면(→'환자 화면으로 가기'), 선생님 내 정보(→'환자 화면으로 가기'), 운영 콘솔 상단(→'환자 화면') — 모두 `index.html`.
- **ops.html 해시 직행(게이트가 덮지 않음)** — `src/app.template.html`(→`ops.html`)에 v160 패치만 추가, v158 로직·검증 유지:
  - `#screen=partner`: 비로그인 포함 `bootRole`에서 게이트를 건너뛰고 `setRole('customer','partner')`.
  - `#screen=tp-home`: `ttokttok_signup_v1.role='therapist'`(환자 앱 로그인 또는 선생님 로그인)이면 게이트 닫고 선생님 홈.
  - `#screen=admin`: `ttokttok_admin_session_v1` 토큰이 있으면 `bootRole`에서 게이트를 건너뛰고, `TT_ADMIN` 정의 직후 `autoAdmin160()`이 `setRole('admin','admin')`(applyHashRoute는 그 사이 guard를 건너뜀).
  - 선생님·관리자 OTP 로그인 직후: `toSession`에서 `admin_token` → `TT_ADMIN.adopt`, `ttFinishLogin`에서 관리자면 `rk='admin'`.
- **세션 키 공유 유지**: `ttokttok_auth_session_v1` · `ttokttok_signup_v1` · `ttokttok_admin_session_v1`.
- `demo.html`은 v158 데모 그대로(무수정).

## 4. 데이터 모델 추가 (`localStorage`)

- `ttokttok_v3_state_v1`에 추가: `profile{name, guardianName, guardianPhone, email, addr}` · `addresses[{id,label,addr}]` · `notifPrefs{booking,chat,promo}` · `consents[]` · `tools.history[{kind,label,value,at}]`
- 예약 항목 추가 필드: `refundId`·`refundRequestedAt`(환불 신청) · `passUseId`(이용권 사용 예약) · `history[{at,action,from,to}]`(일정 변경)
- `window.__ttokttok.version = 'v160'`, `isAdmin()` 추가.

## 5. 검증 (`tests/v3_verify.py` → **142 / 142 통과**)

- 정적: v160·실결제 설정·금지어 13종 0·필수 문구·새 기능 문구 10종·hero 이미지(700×712 JPEG)·스테이지 시안 문구 0·ops.html v158 기능 유지 + 브리지 4종 + 해시 직행 스크립트·demo.html = v158 데모 md5.
- 390×844 @2x 주 여정(v159 계약 유지): 홈·찾기·상세·예약(무료/1회권/10회권·실패 복귀)·로그인·확정 동기화·채팅·전화 문의·마이 시트·lg 8라우트 넘침 0·기록·로그아웃. 콘솔/JS/요청 실패 0.
- **D. v160 기능 여정**(새 컨텍스트, 네트워크 가로채기 — 실결제·실문자 0):
  1회권 결제→완료(.ics·복사)→로그인→홈 다음 방문 카드→결제 내역→영수증→환불 신청(`field=환불 신청`·주문번호)→일정 변경(`action=reschedule`·date·time·id)→이용권 사용 예약(`passId=pass`·차감·exhausted)→취소(`action=cancel`·이용권 복구)→기록 탭(취소 이력)·낙상 위험 체크 0/10점·이력 표시→알림 설정 토글·새로고침 유지·알림함→내 정보 수정·주소 추가·예약 2단계 프리필·주소 칩→회원 탈퇴(OTP→`/api/account/delete`→상태·세션 삭제→게스트).
- **E. 역할 이동·ops 브리지**:
  - `ops.html#screen=partner` 비로그인 직행 → 게이트 닫힘·screen-partner·환자 화면 링크.
  - 관리자 세션 컨텍스트: 마이 '관리자 콘솔로 가기' → `ops.html#screen=admin` 직행 → screen-admin·게이트 닫힘·환자 화면 링크.
  - 선생님(signup therapist) 컨텍스트: 마이 '선생님 홈으로 가기' → `ops.html#screen=tp-home` 직행 → screen-tp-home·게이트 닫힘.
  - 환자 앱 OTP 로그인 `role=admin` → `ops.html#screen=admin` 자동 이동·게이트 없음.
  - 환자 앱 OTP 로그인 `role=teacher` → `ops.html#screen=tp-home` 자동 이동·게이트 없음.
  - ops.html `?test=1` v158 흐름(지원·선생님 홈·정산·일정·운영 콘솔·문의함) 유지.
- PC 1280×800 홈·찾기 가로 넘침 0. 외부 요청은 relay·토스 SDK만.
- 캡처 **31장**: `/workspace/downloads/v160-shot/` (`v160_390_01_home.png` … `v160_390_29_ops_teacher_direct.png`, `v160_390_home_lg.png`, `v160_1280_15_home_pc.png`).
- 보고서 JSON: `tests/_v3_verify_report.json`.

## 6. 남은 것 (P1/P2 — `GAP-v158-vs-v159.md` §14)

- P1(서버 API·스키마): 실시간 채팅(선생님 답장)·채팅 첨부, 방문 일지/평가/재평가/목표/차트(선생님 앱 데이터 서버 동기화), 후기 저장·승인, 10회 완주 45,000P 원장, 예약 확정 문자·알림톡(relay dry_run·잔액), 전자 동의서 이력, 가입 약관 동의 기록, 주소 검색(카카오)·GPS, 인쇄/PDF(확인서·리포트), FAQ 검색 등.
- P2(대표님 결정·실데이터): 카카오 로그인 키, 쿠폰 정책, 카드 등록, 튜토리얼·비교 콘텐츠, 특허 문구, 실 선생님 프로필·후기 데이터.

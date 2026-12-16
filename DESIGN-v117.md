# 똑똑쌤 v117 — 회원 탈퇴 서버 API 연동(ttWipe98 → POST /api/account/delete) · 카카오 알림톡 7종 페이로드 매핑(dry_run 유지)

날짜: 2026-12-16 (수) · 버전: `v117` · 근거: `handoffs/✨-똑똑쌤-v117-개발-탈퇴-api-알림톡-연동-라이브-유지/plan.md`
제약: 토스페이먼츠 카드사 심사 중 — **`gh-pages` 브랜치는 건드리지 않는다(라이브 v116 무변경 유지). `main`에만 커밋·푸시.**
실발송·실결제·실운영 DB 변경 금지 (`window.__TTSMS_LIVE` 미대입 · 서버 notify `dry_run` 유지).

## 1. 한 줄 요약

설정의 **회원 탈퇴**가 이제 기기 기록만 지우지 않고, 먼저 국내 서버 탈퇴 API(`POST https://49-247-132-133.sslip.io/api/account/delete`, `solapi-relay` v2.3)로 **원격 기록(예약 접수·선생님 지원서·문자 알림 기록)**을 지운 뒤 성공(`ok:true`)했을 때만 이 기기 기록을 지운다. 실서비스(문자 인증 로그인)에서는 가입 때 받은 OTP 토큰이 아직 유효하면 문자 인증을 생략하고, 만료됐으면 **문자 인증(6자리) → 서버 삭제** 순서로 진행한다. 시연·점검 모드에서는 기존처럼 이 기기 기록만 지운다. 2026-12-16 발급된 카카오 **PFID `KA01PF2612160125465117VIwgdYkvP3`** 와 **알림톡 7종 템플릿 코드**를 알림 페이로드 매핑(`TT_SMS104.alimtalk`)에 넣고, 관리자 「문자 · 알림」 화면에 7종 카드로 보여 준다. **실발송 플래그는 그대로 꺼 두었다(dry_run).**

## 2. 무엇을 넣었나

### (1) 회원 탈퇴 서버 연동 (`ttWipe98` · `TT_ACCT117` · `#leaveSheet117`)

| 단계 | 동작 |
|---|---|
| ① 설정 > 계정 및 로그인 > 회원 탈퇴 | 확인 시트(기존 `#confirmSheet`) — 문구에 "서버에 접수된 예약·지원서·문자 알림 기록" 추가, 고객센터 031-919-8577 유지 |
| ② 확인(탈퇴하기) | 시연·점검 모드면 기존처럼 `ttWipe98()`로 기기 기록만 지우고 `?bye=1&fresh=1`로 이동 |
| ③ 실서비스 | `#leaveSheet117`(회원 탈퇴 확인 시트) 열림 — 휴대폰 번호(마스킹) 표시 |
| ④ 유효 OTP 토큰 있음 | 인증번호 칸 숨김 · 「탈퇴하기」 누르면 바로 `POST /api/account/delete {phone, token}` |
| ⑤ 토큰 없음·만료 | 「인증번호 받기」→ `POST /api/otp/send {phone}` → 6자리 입력 → 「인증하고 탈퇴하기」→ `POST /api/otp/verify {phone, code}` → 받은 `token`으로 `POST /api/account/delete {phone, token}` |
| ⑥ 성공(`ok:true`) | `ttWipeLocal98()`로 이 기기의 `ttokttok*` 키만 삭제(다른 사이트 키 보존) → `history.replaceState('?bye=1&fresh=1')` → 새로고침 → "회원 탈퇴가 완료됐어요" 토스트 |
| ⑦ 실패 | **기기 기록은 그대로 둔다.** 오류 코드별 안내(`__ttAccount117.errorText`): `auth_failed`/`auth_required` → 인증번호 다시 받기 · `code_mismatch`(남은 횟수) · `code_expired`/`no_code` · `too_many_attempts` · `mass_delete_blocked` → 031-919-8577 · `store_failed`/5xx → "탈퇴 처리 중 문제가 생겼어요…" · 네트워크 오류 |

- **`ttWipe98` 시그니처 확장**: 인자 없이 부르면 기존과 똑같이 기기 기록만 지우고 삭제한 키 수를 반환(기존 테스트 V98-40 호환).
  `ttWipe98({ phone, token|code })`로 부르면 `TT_ACCT117.serverDelete()`를 먼저 호출하고, `ok:true`일 때만 `ttWipeLocal98()`을 실행해 `{ ok:true, removed, server }`를 반환한다(Promise). 실패하면 reject하고 기기 기록은 건드리지 않는다.
- **`window.__ttAccount117`** (`TT_ACCT117`): `version:'v117'` · `endpoint` · `phone()` · `freshToken()` · `serverDelete()` · `errorText()` · `isReal()` · `requestOtp()` · `verifyOtp()`.
  `freshToken()`은 저장된 세션 토큰의 `token_expires_at`이 지금부터 15초 넘게 남았을 때만 쓴다(만료 토큰 재사용 금지).
- **`window.__ttLeave117`**: `open()` · `send()` · `go()` · `close()` (테스트·검증용 훅).
- `#leaveSheet117`는 `role=dialog` · `aria-modal=true` · `aria-labelledby="leaveTitle117"`, `DIALOG_ORDER`에 넣어 **Escape·바깥 탭**으로 닫힌다. 휴대폰 번호를 찾지 못하면(번호 없는 계정) 탈퇴 버튼을 잠그고 031-919-8577로 안내한다.
- 서버 규격은 `work/ttokttok-launch/otp-relay/ACCOUNT-DELETE-API.md`(v2.3) 그대로 — 전화번호는 `01012345678` 형식으로 정규화(`+82 10-…` 허용), `Content-Type: application/json`, 응답의 `total:0`도 성공으로 본다.

### (2) 약관·탈퇴 안내 문구와 공개 페이지 링크 정비

| 자리 | 바뀐 것 |
|---|---|
| 가입 3단계 동의 전문(`#suConsentBody`) | "탈퇴하거나 목적을 다하면 30일 안에 지웁니다" → "앱에서 탈퇴하면 이 기기와 서버에 남은 기록을 바로 지우며, 전화·이메일로 요청하면 30일 안에 지웁니다." + **개인정보 처리방침 · 계정 삭제 안내** 링크 |
| 설정 > 계정 및 로그인 안내(`#setAcctNote98`) | 같은 공개 페이지 링크 2개 추가(설정 `.set-row` 줄 수 21 유지) |
| FAQ > 약관 > 개인정보 처리방침 요약(`TERMS_DOCS.privacy`) | 보유 기간: "앱에서 회원 탈퇴하면 이 기기 기록과 서버 접수 기록을 **즉시 파기**하며, 전화·이메일 요청은 접수 후 30일 안에 파기합니다. 전자 영수증은 5년 보관합니다." + 전문 링크 줄 추가 |
| 회원 탈퇴 시트(`#leaveSheet117`) | 하단에 개인정보 처리방침 · 계정 삭제 안내 링크 |

- 공개 링크(gh-pages 라이브, 이번에 **변경하지 않음**): `https://lcarisma-ctrl.github.io/-/pages/privacy.html` · `https://lcarisma-ctrl.github.io/-/pages/account-deletion.html` — 2026-12-16 HTTP 200 확인, 루트 `index.html` md5 `5b3514f30d6f3977679ef4848d650bfb`(v116) 그대로.
- **사본 갱신(배포 대기)**: `work/ttokttok-play-listing/pages/privacy.html`(시행일 2026-12-16 · v1.1)과 `account-deletion.html`에 "앱 탈퇴 시 서버 접수 기록까지 즉시 삭제" 문구를 반영해 두었다. `04-데이터-안전-설문.md`도 "즉시 삭제"로 갱신. **gh-pages 푸시는 토스 심사 승인 뒤 별도 진행**(이 작업에서는 금지).

### (3) 카카오 알림톡 페이로드 매핑 (dry_run 유지)

`TT_SMS104` 안에 `ALIMTALK`(전역 노출 `sms.alimtalk`, `sms.alimtalkFor(key, ctx)`)를 추가했다.

- `pfid: 'KA01PF2612160125465117VIwgdYkvP3'` · `channel: '똑똑쌤'` · `status: 'review'`(전부 검수진행중)

| 이벤트 키 | 템플릿 | 솔라피 코드 | 변수 |
|---|---|---|---|
| `book.received` | 예약 접수 | `AHixdUlxeT` | 고객명 · 접수번호 · 희망일시 · 지역 |
| `book.confirmed` | 예약 확정 | `HspbWI87Fw` | 고객명 · 방문일시 · 선생님명 · 방문주소 · 회차 |
| `book.changed` | 예약 변경 | `0dEFteVmYh` | 고객명 · 변경전일시 · 변경후일시 · 선생님명 · 방문주소 |
| `book.canceled` | 예약 취소 | `vAoSCXytsa` | 고객명 · 취소일시 · 방문일시 · 처리내용 |
| `visit.remind` | 방문 전날 안내 | `PdUyb9NBkc` | 고객명 · 방문일시 · 선생님명 · 방문주소 |
| `chat.reply` | 상담 답변 등록 | `s5wpS6Ngwz` | 고객명 · 문의요약 |
| `admin.new` | 관리자 신규 접수 | `I7Xqbrw9N1` | 접수번호 · 고객명 · 연락처 · 희망일시 · 지역 · 유입경로 |

- `compose(key, ctx)` 결과(그리고 미리보기·기록·dry_run 페이로드)에 `alimtalk: { pfid, templateCode, templateName, status, variables }` 블록이 붙는다. `deliver()`의 live fetch 본문에도 `alimtalk` 필드를 싣도록 규격만 넣어 두었다(지금은 live가 꺼져 있어 fetch 자체가 없다).
- `TPL`에 `visit.remind` · `chat.reply` 두 문자 문구를 더해 **12종**이 되었다(관리자 「문자 · 알림」 화면 제목·요약도 12종으로). `admin.new`·`book.*` 변수는 `smsCtx104()`가 넘기는 `address · round · before · canceledAt · result · summary · phone · source`로 채운다(값이 없으면 빈 문자열 — 지어내지 않음).
- 관리자 「더보기 > 문자 · 알림」에 **카카오 알림톡 7종(검수 진행 중)** 카드 7장 + PFID 줄 추가(`#sms104Alimtalk`).
- **실발송 없음**: `window.__TTSMS_LIVE` 미대입 · `mode()`는 demo/test · 알림톡 `status:'review'`(검수 승인 전). 서버 `ttokttok-notify`는 `dry_run` 그대로 두었고, 서버 `ALLOW_TEMPLATES`(10종)에 새 `visit.remind`·`chat.reply` 키는 아직 없다 — 운영 전환 때 서버 설정·솔라피 새 계정 키와 함께 손댈 일이다.

### (4) 버전 표기·계약

- `<meta name="app-version" content="v117">` · 마이페이지 푸터 `똑똑쌤 v117` · 설정 시트 `똑똑쌤 v117 · 화면 표시…`.
- 기존 테스트의 버전 계약 `v116` → `v117` 일괄 갱신(63개 jsdom 스위트 + app.v116.test.js), `qa_gate.py` JSDOM_SUITES에 `app.v117.test.js` 추가, `_run_jsdom_v117.py` 추가, `e2e_chromium.py`에 `run_v117_flow` 추가.
- 계약 갱신 4건(근거)
  | 계약 | 이전 | 이후 | 이유 |
  |---|---|---|---|
  | `app.v76` F2 index 크기 여유 | +840KB | **+860KB** | 탈퇴 시트·문자 인증 흐름·알림톡 매핑으로 +20.4KB(2,752,649B · F1 2,760KiB 안) |
  | `app.v38` DF5 개인정보 문구 | `/회원 탈퇴 후 30일 안에 파기/` | `/회원 탈퇴하면[^<]*즉시 파기하며/` + `/30일 안에 파기/` | 앱 탈퇴는 즉시, 전화·메일 요청만 30일 |
  | `app.v117.test.js` 신규 | — | **67검사** | 탈퇴 API·OTP 흐름·실패 시 보존·알림톡 7종 |
  | `e2e_chromium.py` v117 흐름 | — | **26검사** | 실브라우저 탈퇴(토큰 생략/문자 인증)·알림톡 카드·링크 |

## 3. CSS·크기

- CSS **548,483자**(상한 550,500 · 여유 **2,017** ≥ 2,000) · `@media` **179**(≤180) · 중괄호 5,845/5,845.
- 더한 CSS 규칙 1개뿐: `.tt117-a`(공개 페이지 링크 밑줄·색). 나머지는 기존 클래스(`sheet-backdrop`·`set-form`·`cf98-acts`·`cf98-note`·`su-err`·`mt-8`·`btn is-danger`·`admin-card`) 재사용.
- `index.html` **2,752,649B** (v116 2,732,145B → +20,504B) · DOM 노드 **8,696**(v116 상한 8,900 안).

## 4. 검증 (2026-12-16, 로컬)

| 검사 | 결과 |
|---|---|
| `python3 build.py` · `qa_gate.py --only build` | `app-version v117` · 2,752,649 bytes · OK |
| `app.test.js` 4파트 | **336 · 310 · 286 · 253 = 1,185 / 0 failed** |
| jsdom 66스위트(v32~v117) | **0 failed** · 신규 `app.v117.test.js` **67검사** |
| `tests/qa_v24.py` 8파트 | **250 · 135 · 94 · 172 · 172 · 94 · 172 · 172 = 1,261 / 0 failed** |
| Chromium E2E | base **406/0** · v38 **78/0** · v66 **74/0** · v78 **128/0** · v87 **148/0** · v98 **59/0** · v112 **22/0** · **v117 26/0** |
| `tests/ui_rules.py --base local` | 화면 80개(390·1280) **위반 0** |
| `qa_gate.py --only contrast` | 라이트·다크 WCAG AA **통과**(본문 대비 위반 0) |
| 390/1280 실화면 캡처(로컬 HTTP 127.0.0.1:8766) | 8장 · **가로 넘침 0 · JS 오류 0** |

- 캡처: `downloads/ttoktok-v117/` — `v117-390-settings-account.png` · `v117-390-leave-confirm.png` · `v117-390-leave-token.png` · `v117-390-leave-otp.png` · `v117-1280-leave-otp.png` · `v117-390-faq-privacy.png` · `v117-390-admin-alimtalk.png` · `v117-1280-admin-alimtalk.png`
- 실발송 0 · 실결제 0 · 실서버 `/api/account/delete` 호출 0(테스트는 모두 `fetch` 스텁) · **gh-pages 무변경**(라이브 index md5 `5b3514f30d6f3977679ef4848d650bfb`).

## 5. 남은 일 (토스 심사 승인 뒤)

1. **gh-pages 배포**: `main`의 `index.html`(v117)과 갱신한 `pages/privacy.html`·`pages/account-deletion.html`을 gh-pages에 올린다(루트 index만 v116 유지 중).
2. **서버 측 알림톡 실제 연동**: `ttokttok-notify`가 `alimtalk` 블록을 받아 솔라피 알림톡으로 보내도록(새 똑똑쌤 솔라피 계정 API 키·잔액 충전·검수 승인 후로 미룸). `ALLOW_TEMPLATES`에 `visit.remind`·`chat.reply` 추가.
3. **운영 전환**: `window.__TTSMS_LIVE = true`와 서버 `NOTIFY_MODE=live`는 대표님 확인 뒤에만(현재 둘 다 꺼짐).
4. **실제 탈퇴 1건 점검**(더미 번호)은 서버 `deletions.jsonl`에 `via:token` 기록이 남는지 확인하는 단계로 별도 진행(운영 DB 변경이라 이번 범위 밖).

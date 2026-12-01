# 똑똑쌤 v61 — 휴대폰 문자 인증 로그인 · 원테이크 가입 3단계

| 항목 | 값 |
|---|---|
| 버전 | **v61** (2026-12-01) |
| 한 줄 | 번호 하나로 시작하는 **원테이크 가입(3화면)** + **솔라피 문자 인증** 로그인 |
| 승인 | 임현수 님 2026-12-01 통화 — "솔라피로 진행해 주고", "로그인하면 다음에 계속 로그인이 되는 거지?", "어른들도 쉽고 간편하게, 원테이크로 갈 수 있는 구조" |
| 서버 | Supabase `ttokttok-sam`(조직 `ttokttok`, 서울 `ap-northeast-2`) + Edge Function `send-sms-hook` → 솔라피 |

---

## 1. 왜 이렇게 만들었나

- 지금까지 앱의 가입은 **첫 문**이었다(시작 게이트 → 번호 → **역할 카드 3개** → 바로 가입). 어르신·보호자에게 결정이 너무 많고, 실제 본인 확인이 없었다.
- v61은 가입을 **예약의 첫 화면**으로 옮기고, 결정을 **세 번**으로 줄인다: ① 번호 ② 문자로 온 6자리 ③ 이름 + 「전체 동의하고 시작」.
- 비밀번호·아이디·역할 선택·주소·생년월일을 **받지 않는다**. 주소는 예약에서, 건강정보 동의는 환자 정보 화면에서(legal/07 설계 그대로).

## 2. 첫 화면

```
똑똑쌤                      [전국 17개 시·도]
· 국가면허 검증 선생님 / 병원 이동 없이 집에서 / 투명한 비용 구조
  ┌──────────────────────────────┐
  │           예약하기            │  ← 주 동작(.gate-cta, 그라디언트, 56px)
  └──────────────────────────────┘
  ┌──────────────────────────────┐
  │  ☎  전화로 도와드리기          │  ← 보조(.gate-cta2, 아웃라인, 56px)
  └──────────────────────────────┘
   서비스 지역 확인하기 · 로그인 · 둘러보기
              선생님으로 지원하기            ← 하단 링크로 분리
  똑똑쌤은 의료기관이 아니며 의료행위를 제공하지 않습니다.
```

- **가입 버튼이 첫 화면에 없다.** 「예약하기」를 누르면 곧바로 가입 시트 1단계(번호 한 칸)가 열린다 — 화면은 하나, 입력은 하나.
- 「로그인」은 같은 시트를 열되, 이미 계정이 있으면 **3단계를 건너뛰고** 바로 들어간다(아래 §5).
- 「선생님으로 지원하기」는 지원서(4단계)로 — 보호자 흐름과 섞이지 않는다.
- 「둘러보기」는 기존 미가입 둘러보기 그대로.

## 3. 가입 3단계 (한 화면에 하나)

| 단계 | 화면 | 입력 | 서버 |
|---|---|---|---|
| 1 | 휴대폰 번호를 넣어 주세요 | 번호 1칸(숫자 키패드·전화 자동완성) | `POST /auth/v1/otp` → GoTrue → **Send SMS Hook** → 솔라피 `POST /messages/v4/send` |
| 2 | 문자로 온 6자리를 넣어 주세요 | 6칸(`autocomplete="one-time-code"`, 자동 채움·자동 다음 칸·지우기) | `POST /auth/v1/verify {type:'sms'}` → **세션(access+refresh)** |
| 3 | 이름만 알려 주세요 | 이름 1칸 + 동의 | `POST /rest/v1/users` 1행 + `POST /rest/v1/consent_records` 2행(필수) |

- **재발송 60초**(버튼에 남은 초 표시), 인증번호 유효 **3분**(`sms_otp_exp=180`), 6자리(`sms_otp_length=6`).
- 잘못된 번호·발송 실패·틀린 코드·만료를 각각 사람 말로 안내하고, 실패하면 **세션을 만들지 않는다**.
- 실패 잦은 경우를 위해 1단계에 "이미 쓰고 계신 번호라면 그대로 이어져요"를 남긴다.

### 3-1. 동의 — 필수 2 + 선택 1

```
┌ 이용약관·개인정보 수집·이용 동의  [필수]  ▾ ┐   ← 기본은 접힘(3줄 요약 → 전문)
┌──────── 전체 동의하고 시작 ────────┐   ← 유일한 큰 버튼(58px)
  이 버튼을 누르면 이용약관과 개인정보 수집·이용(필수 2개)에 동의해요.
  만 14세 이상만 가입할 수 있어요.
- - - - - - - - - - - - - - - - - - - - - -   ← 구분선
☐ 광고성 정보 받기 (선택)  안 받아도 괜찮아요 · 언제든 끌 수 있어요   ← 기본 꺼짐
```

- 「전체 동의하고 시작」은 **필수 2개만** 동의한다. 선택(광고)은 구분선 아래 **별도 1줄·기본 꺼짐**이며 버튼에 묶지 않는다(개인정보 보호법 §22 — 필수/선택 구분).
- 필수 동의 박스에는 **체크 표시를 두지 않는다**. 체크는 이용자가 직접 켜는 선택 항목에만 쓴다(미리 체크된 동의처럼 보이지 않게).
- 동의 기록은 `consent_records`에 **쌓기만** 한다: `doc_code`(terms-guardian·privacy-collect·marketing) · `doc_version`(v1) · `required` · `agreed` · `method`(all_button/single_check) · `screen`(signup_step3) · `session_id`(같은 가입의 행을 묶음).

## 4. 크기·접근성 (60~70대 기준)

| 요소 | 값 |
|---|---|
| 본문 | **17px**(설명) / 제목 24px / 입력 21px |
| 버튼 | 56~58px, 터치 영역 44px 이상(`.su-link`·`.su-opt`) |
| 한 화면 입력 | **2개 이하** (1단계 1칸, 2단계 6칸은 한 덩어리, 3단계 2칸) |
| 인증번호 | 6칸, 각 60px 높이, 320px에서도 한 줄(간격 5px로 줄임) |
| 첫 화면 | 320×568에서도 두 버튼·법적 고지까지 **한 판**(≤880/≤700/≤640 단계로 여백·설명 접기) |
| 대비 | 라이트·다크 모두 WCAG AA(contrast_v45.py 게이트) |

## 5. 로그인 유지 (요구: "다음에 계속 로그인")

- 세션(access·refresh)을 이 기기(`ttokttok_auth_session_v1`)에 저장한다.
- 부팅 때 세션이 **만료 60초 이내면** 조용히 `grant_type=refresh_token`으로 갱신한다(화면 깜빡임 없음).
- 서버 설정: `sessions_timebox=0`·`sessions_inactivity_timeout=0`(절대·무활동 로그아웃 없음), `refresh_token_rotation_enabled=true`(회전), `jwt_exp=3600`.
- **세션이 사라졌으면**(저장 삭제·기기 변경) 저장된 이름·역할만으로 들어가지 않고 **다시 번호 인증**을 받는다 — v58의 "저장된 계정 카드로 바로 입장"은 시연(데모) 경로에서만 유지된다.
- 확인(2026-12-01): 새로고침·재방문·`?gate=1` 재진입 모두 홈 유지(`tests/live_check_v61.py` 29/29), 만료 세션은 refresh 1회로 복구(`app.v61.test.js` V61-63).

## 6. DB (마이그레이션 `supabase/migrations/2026-12-01-v61-auth-consent.sql`)

| 객체 | 내용 |
|---|---|
| `users` +컬럼 | `privacy_agreed_at` · `marketing_agreed(at)` · `marketing_withdrawn_at` · `terms_version` · `privacy_version` · `signup_completed_at` · `signup_channel(app/callback/admin)` |
| `users` 정책 | **본인 행 생성** 허용(`auth_uid = auth.uid() and role='customer'`) — 스스로 관리자가 되는 길 차단 |
| `users` 트리거 | `guard_user_role_change` — role 변경은 관리자만(42501) |
| `consent_documents` | 동의 문서 원본(코드·버전·전문·3줄 요약·해시). v1 3종 시드 |
| `consent_records` | 동의 기록(불변). select/inspect 본인·운영자, insert 본인만, update/delete 정책 없음 |
| `phone_verifications` | 문자 발송·인증 감사 기록(서버 전용, 클라이언트 권한 0) |

검증(2026-12-01, anon/authenticated 실호출):
`users` 본인 insert 201 · 동의 2행 201 · 본인 행만 조회 · **anon `users` 401** · **남의 auth_uid insert 403** · **스스로 role=admin 403** · 남의 동의 0행 · refresh 200.

## 7. 솔라피 연동 구조

```
앱 ── signInWithOtp({phone}) ──▶ Supabase GoTrue ──(Send SMS Hook, 서명)──▶ Edge Function send-sms-hook
                                                                              └─ HMAC-SHA256 서명 → 솔라피 POST /messages/v4/send
앱 ◀── verifyOtp(6자리) ───────▶ GoTrue ──▶ 세션(access·refresh)
```

- 시크릿은 **Edge Function secrets에만**: `SOLAPI_API_KEY` · `SOLAPI_API_SECRET` · `SOLAPI_SENDER`(010-3348-8577, 수케어 발송번호) · `SEND_SMS_HOOK_SECRET`(`v1,whsec_…`). 코드·커밋·문서·채팅에 값이 없다.
- 함수는 훅 서명(standardwebhooks)을 검증하고, 실패하면 401로 거절한다. 인증번호는 로그·DB에 남기지 않으며 발송 결과(`sent`/`failed`)와 솔라피 오류 코드만 `phone_verifications.meta`에 남긴다.
- **현재 막힌 것**: 솔라피 API 키에 **IP 허용 목록**이 걸려 있어 Supabase(서울 리전)에서 나가는 요청이 `403 허용되지 않은 IP`로 거절된다(문자 발송 0건). 임현수 님 결정으로 **서버용 새 API 키(IP 제한 없음)** 를 발급받아 secrets만 교체하면 바로 동작한다.

### 7-1. 서버용 솔라피 키로 교체하는 절차 (새 키를 받으면)

```bash
# 1) 값은 셸 기록에 남기지 않도록 환경변수로만 넣는다
export SUPABASE_ACCESS_TOKEN=<프로젝트 한정 Management API 토큰>
cd work/ttokttok-ci-push

# 2) 시크릿 두 개만 교체 (발신번호는 그대로)
/workspace/scratch/ttokttok-auth/node_modules/.bin/supabase secrets set \
  --project-ref yeysiekzdtmykumyxqog \
  SOLAPI_API_KEY="$NEW_SOLAPI_KEY" SOLAPI_API_SECRET="$NEW_SOLAPI_SECRET"

# 3) 발송 확인 — 임현수 님 번호로만
curl -s -X POST "https://yeysiekzdtmykumyxqog.supabase.co/auth/v1/otp" \
  -H "apikey: <publishable 키>" -H "Content-Type: application/json" \
  -d '{"phone":"+821092188577","create_user":true,"channel":"sms"}'
# → 200 이면 문자 도달. 실패하면 phone_verifications 의 meta.error 를 확인한다.
#   (IP 제한: "허용되지 않은 IP", 잔액 부족: "Not enough cash" 등)
```

## 8. 되돌리기 (시연 경로 보존)

- `?auth=demo` (또는 `localStorage.ttokttok_auth_mode_v1='demo'`) → **기존 역할 카드 3개 가입 경로**가 그대로 나온다. 문자도 서버도 부르지 않는다.
- E2E 묶음(`tests/e2e_chromium.py`)은 이 플래그로 시연 경로를 검증한다(v32~v60 흐름 3,000여 검증 유지).
- 새 경로를 끄고 싶으면 `supabase.config.json`을 비우면 된다(설정이 없으면 자동으로 데모 모드).

## 9. 검증

| 묶음 | 결과 |
|---|---|
| `tests/app.v61.test.js` (신규, 가짜 Supabase) | 62 통과 / 0 실패 — 3단계 흐름·동의 2행·광고 미동의·기존 회원 3단계 생략·실패 안내·시연 플래그·로그인 유지 |
| `tests/app.test.js` + `app.v32~v60.test.js` | 전부 0 실패(버전 표기 v61 반영) |
| `tests/live_check_v61.py` (Chromium) | 29 통과 — 320·390·1280 × 라이트/다크 스크린샷, 가로 넘침 0, 로그인 유지 3종 |
| RLS 실호출 | 본인 insert/조회 OK, anon 401, 남의 행 403, 역할 상승 403 |
| 스크린샷 | `preview/v61_gate_{320,390,1280}_{light,dark}.png` · `v61_signup_step1_390` · `v61_signup_step3(_open)_390` · `v61_signup_error_390` · `v61_relogin_390` |

## 10. 남은 일

1. **솔라피 서버용 키** → secrets 교체 → 실제 문자 1~2건 송수신 확인(임현수 님 번호만).
2. 가입 완료 뒤 **예약으로 이어지는 흐름** — 지금은 가입 후 홈으로 보낸다. 예약 도중 가입했으면 `startBooking()`으로 복귀시키는 편이 "원테이크"에 더 맞다.
3. 보호자앱의 나머지 화면(SMS 인증 이후)을 `TtStorage` remote 어댑터로 서버에 연결(현재는 예약·일지가 이 기기 저장).
4. 선생님·관리자 로그인도 같은 OTP로 통일할지(현재 선생님은 지원서 경로, 관리자는 시연).
5. 오픈 전 개인정보 처리방침의 수탁사(솔라피·Supabase) 고지, 국외 이전 표기(Supabase 서울 리전).

# 똑똑쌤 (ttokttok)

방문재활 플랫폼 '똑똑쌤'의 웹앱입니다. 서버·결제·외부 발송과 연결하지 않고, 데이터는 이 브라우저에만 저장합니다(시연용).

- 라이브: https://lcarisma-ctrl.github.io/-/?v=70 (`gh-pages` 브랜치)
- 이 브랜치(`main`): 앱 원본과 검증 스크립트
- **v61부터 로그인은 휴대폰 문자 인증(Supabase Auth + 솔라피)** — 첫 화면 「시작하기」 → 번호 → 6자리 → 이름+동의.
  시연(데모) 가입 경로는 `?auth=demo` 로 남아 있다.
- **v70**: **마감 2차** (`DESIGN-v70.md`) — 홈에서 카드를 가로지르던 모드 진입 알약(하단 토스트)을 없애고 낭독기 안내만 남겼다.
  선생님 찾기의 전문분야·권역 칩은 44px로 키우고 **넘치는 동안만** 끝 페이드(끝에 닿으면 사라짐)를 걸었으며, 초록 배지·아이콘은
  중립 회색으로 낮춰 파랑(행동)·검정(필터 선택)만 강조로 남겼다. 시연 시드에 **유료(1회권) 방문 완료 + 영수증**을 넣어 방문 확인서에
  결제수단·90,000원이 찍히고 인쇄/PDF 1쪽으로 나오며, v54 E2E '안내 상자 위끝' 경합(부드러운 스크롤이 늦게 끝나 상자를 밀어 올림)을
  원인부터 고쳐 40회 중 40회 통과한다.
- **v69**: **마감 패스** (`DESIGN-v69.md`) — 위아래 유리 바가 반투명이라 스크롤 글자가 비쳐 두 겹으로 읽히던 것을
  바를 거의 불투명(0.985)으로 올려 없앴고, 넓은 화면에서 홈 카드가 줄 높이만큼 늘어나 카드 안에 흰 여백만 남던 것을
  내용만큼만 앉게 고쳤다. 둘러보기 첫 화면은 게이트와 같은 헤드라인을 반복하지 않고(짧은 안내 + 평가 안내 + 선생님 3행),
  띠는 한 줄, 둘러보기에서는 알림 숫자를 감춘다(알림·회차권은 가입 시트로). 선생님 찾기의 보기 전환·정렬은 한 줄 도구줄,
  전문분야는 알약 칩 줄로 정리했고, 예약 진행 바는 마스크를 트랙에 걸어 1/4에서 한 칸만 차게 했다(네 칸이 다 차 보이던 결함).
  내 정보의 '이용 가이드'는 인사 카드의 마지막 줄로 옮겼다.
- **v68**: **애플·토스 스타일 전면 리디자인**(`DESIGN-v68.md`). 바탕 안개 회색 · 카드 순백 22px(테두리 없이 그림자) ·
  제목 26~30px/800 · 위아래 바 반투명 유리 · 누름 scale(.975). 첫 화면에서 **전화 버튼·사진·안내 칩을 걷어내고**
  브랜드 심볼 + 두 줄 헤드라인 + **시작하기** 하나로 줄였고, 전화 상담·전화 예약은 **내 정보 > 고객센터**로 모았다.
  둘러보기에서는 **시드 예약('12.04 박서준 · 8회권')을 없애고** 첫 방문 평가 안내 + 내 주변 선생님 3행만 보여 준다.
- **v67**: 둘러보기 상단 띠(`.guest-bar`)의 안내문이 **한 글자씩 세로로 찌그러지고** 「가입하기」가 가로를
  독점하던 결함(아이폰 Safari 제보)을 고쳤다. 기본 `.btn{width:100%}`를 `.guest-bar .btn`의 `flex:0 0 auto`가
  되돌리지 않아(flex-basis:auto) 버튼이 컨테이너 폭 100%를 쓰고 문구 칸은 0px까지 밀렸다 — v58부터 있던 결함이며
  guest 모드 띠 폭을 재는 검사가 없어 남아 있었다(`DESIGN-v67.md`). 같은 함정의 `.voice-row .btn`도 함께 수정.
- **v66**: 인증번호 6칸을 격자로 바꿔 320px에서도 여섯 칸이 다 들어오고(터치 규칙의 인라인 44px가 원인이었다),
  한 자리 입력·Backspace로 앞 칸 지우기·6자리 붙여넣기·완성 표시가 손에 붙는다. 로그인 1·2·3단계를
  320·390·667(가로)·1280 × 라이트/다크 × 보통/아주 크게로 훑어 가로 토스트 띠·3단계 버튼·아주 크게 첫 화면을 마감(`DESIGN-v66.md`).
- **v64**: 첫 화면과 로그인을 **전체 화면**으로 탈바꿈했다(`DESIGN-v64.md`).
  첫 화면은 브랜드 → 사진 한 장 → 굵은 두 줄 → 여백 → 54px 버튼 둘 → 조용한 링크(네 칩은 걷어냄).
  로그인은 좁은 바텀시트 대신 **100dvh 전체 화면**(뒤로가기 ‹ · 제목 하나 · 54px 입력/버튼 · 1→2→3단계).
  문자 인증 실패는 원인별 한국어 안내 + 「전화로 도와드릴까요?」로 사람에게 닿게 했고,
  빈 번호 칸이 blur되며 오류 줄이 생겨 닫기 버튼이 손가락 밑에서 움직이던 버그(시트가 안 닫힘)를 고쳤다.
- **v63**: 글꼴(Pretendard 자체 호스팅)·글자 눈금·여백·흰 카드·목록·버튼·탭바를 **전 화면 한 벌**로 맞췄다.

## 구성

| 경로 | 내용 |
|---|---|
| `src/app.template.html` | 앱 전체(HTML·CSS·JS 한 파일). 로고 자리만 비어 있다 |
| `assets/` | 로고 PNG(180·512) · 히어로 사진 `hero-v62.jpg` · Pretendard 서브셋 폰트 2종 |
| `build.py` | 템플릿의 로고 자리에 base64를 넣어 `index.html` 생성 |
| `index.html` | 빌드 결과 — `gh-pages`에 올라가는 파일과 같다 |
| `tests/` | jsdom 단위 검증·대비(WCAG AA)·E2E·전수 QA |
| `tests/live_check_v64.py` | 첫 화면·로그인 전체화면·문자 인증 오류 안내(응답 mock, 실제 문자 0건) |
| `tests/live_check_v70.py` | v70 계약(모드 알약 없음·칩 동적 페이드·44px·중립 배지·유료 확인서·목표 3개) 검증 — 로컬·라이브 공용 (`preview/v70_*`) |
| `tests/live_check_v69.py` | v69 계약(유리 바 불투명·둘러보기 한 줄·찾기 도구줄·진행 바 한 칸·내 정보 목록 8줄) 검증 — 로컬·라이브 공용 (`preview/v69_*`) |
| `tests/live_check_v68.py` | v68 계약(첫 화면·둘러보기 가짜 데이터 없음·고객센터 전화 상담) 검증 — 로컬·라이브 공용 (`preview/v68_live_*`) |
| `tests/live_check_v67.py` | 둘러보기 띠 계약(문구 폭·버튼 폭·잠금 3탭·가입하기) 검증 + `preview/v67_guest_*` |
| `supabase.config.json` | 앱이 쓸 Supabase URL·publishable 키(공개 값). 비밀값은 여기 넣지 않는다 |
| `supabase/functions/send-sms-hook/` | Auth 「Send SMS Hook」 Edge Function — 솔라피로 인증번호 문자 발송 |
| `.github/workflows/qa.yml` | 푸시·PR마다 빌드 → jsdom → 대비 자동 검증 |

## 검증

```bash
npm ci --prefix tests                      # jsdom
pip install playwright && playwright install chromium   # 대비 검증용

python3 tests/qa_gate.py                    # build → jsdom → e2e → qa → contrast 전부
python3 tests/live_check_v69.py             # v69 마감 계약 105 검증 + preview/v69_* 스크린샷
python3 tests/live_check_v69.py https://lcarisma-ctrl.github.io/-/?v=70   # 같은 계약을 라이브에서
python3 tests/live_check_v68.py             # v68 첫 화면·둘러보기·고객센터 68 검증 + preview/v68_live_* 스크린샷
python3 tests/live_check_v68.py https://lcarisma-ctrl.github.io/-/?v=68   # 같은 계약을 라이브에서
python3 tests/live_check_v67.py             # v67 둘러보기 띠(문구 폭·버튼 폭·잠금탭) 107 검증 + preview/v67_guest_* 스크린샷
python3 tests/live_check_v64.py             # v64 첫 화면·전체화면 로그인·오류 안내 78 검증 + preview/v64_* 스크린샷
python3 tests/live_check_v63.py             # v63 전 화면 통일 + 32 검증 + preview/v63_* 스크린샷
python3 tests/live_check_v62.py             # v62 계약(한 판 수납·시트 분기·튜토리얼) 회귀 확인
python3 tests/live_check_v61.py             # 문자 인증 화면 스크린샷 + 로그인 유지 확인(문자 안 보냄)
python3 tests/qa_gate.py --only build,jsdom,contrast    # CI가 도는 세 단계
```

- `tests/qa_gate.py --only contrast`는 라이트·다크 × 375·768·1024·1280에서 WCAG AA 위반이 있으면 0이 아닌 코드로 끝납니다.
- `tests/e2e_chromium.py`(흐름 3,000여 검증)와 `tests/qa_v24.py`(전수 QA)는 로컬 전용입니다.

## 배포

```bash
python3 build.py
# index.html을 gh-pages 브랜치에 올린다
git subtree push --prefix . origin gh-pages   # 또는 gh-pages 체크아웃 후 index.html만 커밋
```

단가·수수료·정산 규칙(90,000/70,000원 · 수수료 22.2% · D+3·15일/말일)과 시드 예약번호(`TT-261021-7302`)·백업 스키마(`ttokttok.v23`)는 테스트로 고정되어 있습니다.

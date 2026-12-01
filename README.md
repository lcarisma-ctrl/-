# 똑똑쌤 (ttokttok)

방문재활 플랫폼 '똑똑쌤'의 웹앱입니다. 서버·결제·외부 발송과 연결하지 않고, 데이터는 이 브라우저에만 저장합니다(시연용).

- 라이브: https://lcarisma-ctrl.github.io/-/?v=63 (`gh-pages` 브랜치)
- 이 브랜치(`main`): 앱 원본과 검증 스크립트
- **v61부터 로그인은 휴대폰 문자 인증(Supabase Auth + 솔라피)** — 첫 화면 「예약하기」 → 번호 → 6자리 → 이름+동의.
  시연(데모) 가입 경로는 `?auth=demo` 로 남아 있다.
- **v63**: 글꼴(Pretendard 자체 호스팅)·글자 눈금·여백·흰 카드·목록·버튼·탭바를 **전 화면 한 벌**로 맞췄다.
  첫 화면은 브랜드 → 사진 → 굵은 두 줄 → 큰 버튼 두 개, 로그인 시트는 제목 하나, 내 정보는 2열 요약 + 한 줄 목록.
  짙은 남색 요약 카드(일지·선생님 홈·관리자)를 흰 카드로 바꿨다(`DESIGN-v63.md`).

## 구성

| 경로 | 내용 |
|---|---|
| `src/app.template.html` | 앱 전체(HTML·CSS·JS 한 파일). 로고 자리만 비어 있다 |
| `assets/` | 로고 PNG(180·512) · 히어로 사진 `hero-v62.jpg` · Pretendard 서브셋 폰트 2종 |
| `build.py` | 템플릿의 로고 자리에 base64를 넣어 `index.html` 생성 |
| `index.html` | 빌드 결과 — `gh-pages`에 올라가는 파일과 같다 |
| `tests/` | jsdom 단위 검증·대비(WCAG AA)·E2E·전수 QA |
| `supabase.config.json` | 앱이 쓸 Supabase URL·publishable 키(공개 값). 비밀값은 여기 넣지 않는다 |
| `supabase/functions/send-sms-hook/` | Auth 「Send SMS Hook」 Edge Function — 솔라피로 인증번호 문자 발송 |
| `.github/workflows/qa.yml` | 푸시·PR마다 빌드 → jsdom → 대비 자동 검증 |

## 검증

```bash
npm ci --prefix tests                      # jsdom
pip install playwright && playwright install chromium   # 대비 검증용

python3 tests/qa_gate.py                    # build → jsdom → e2e → qa → contrast 전부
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

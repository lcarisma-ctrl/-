# 똑똑쌤 v153 — 상품 하단 구매 버튼 겹침 해소 · 전 화면 하단 가림 0px² 교차 감사 · 미사용 CSS 변수 6개 정리

기준: `main` v152(`eb03dcc`) → v153. 라이브 `gh-pages`(`9f602a8`, v152)는 건드리지 않았다. 실결제·실문자·실알림톡 0건(캡처·검증 모두 토스 스텁 · sslip 요청 가로채기 · 시연 결제 계약).
`작업치료사` 26 · `물리·작업치료사` 37 그대로(`재활치료사` 0건). 운영시간 문구 5곳은 대표님 결정 대기 중이라 그대로 두었다.

| 항목 | v152 | v153 | 상한/기준 |
|---|---|---|---|
| index.html | 2,728,939 B (여유 97,301) | **2,731,224 B (여유 95,016)** | 2,826,240 B · 여유 ≥30KB |
| CSS | 538,161자 (여유 19,839) | **537,876자 (여유 20,124)** | 558,000자 · 여유 ≥12,000 |
| CSS 중괄호 | 5,676 / 5,676 | **5,677 / 5,677** | 균형 |
| `@media` | 181 | **181** | ≤190 |
| `font-size:` | 1,540 | **1,540** | — |
| border-radius 선언 / 토큰 | 866 / 666 | **866 / 666** | — |
| CSS 주석 | 93 | **94** (v153 1) | 계약 주석 보존 |
| JS/HTML `/*` 마커 | 710 | **712** (v153 2) | ≤750 |
| CSS 변수 고유 이름 / 선언 | 508 / 582 | **502 / 572** | 미사용 5(계약 4 + --teal-fill-2) |

## 1) 상품 페이지 하단 구매 버튼 겹침 해소 (최우선)

### 원인 규명
- v152 라이브 캡처 `downloads/v152-live-shot/v152_live_390_02_product_p10.png` 는 **스크롤 중간 상태**였다(게스트 → `상품 안내 · 가격 보기` → 10회권 선택 → `상품 정보` 펼침 → `details[0].scrollIntoView({block:'center'})`, scrollY≈330 / maxScroll≈471).
- `#screen-product .p101-buy` 는 고정(fixed/sticky) 카드가 아니라 **화면 맨 끝의 일반 흐름 블록**이었다. 5탭 하단 바(`nav.tabbar[data-mode="customer"]`, `position:fixed; bottom:10px; height:62px` → 상단 772px)가 스크롤 내용 위에 떠 있어서, 위 상태처럼 카드가 탭바 경계를 걸칠 때 **버튼 아래쪽이 탭바 뒤로 잘려 보였다**(겹침 ≈ 21,700px²).
- 반면 **스크롤 최하단**에서는 `.screen{padding-bottom:10px!important}` + `.app{padding-bottom:96px}` 로 카드–탭바 34px 여백이 있어 의도한 겹침은 없었다. 다만 34px 은 [v153] 기준으로 여유가 작고, 스크롤 중 걸침은 그대로 남는 문제였다.

### 수정
1. **구매 카드 탭바 위 고정(겹침 0px²)** — `tmp/v153` → 템플릿 끝 `<script>` 에 v153 모듈 추가(`window.__ttokttokBuyDodge153 = { sync, version: 'v153' }`).
   - `scroll`(passive)·`resize`·`toggle`(details 펼침)·`#screen-product` 내부 클릭·`body.class` 변화를 rAF 1회로 묶어 `apply()` 실행.
   - 카드의 **흐름 위치**(현재 transform 보정: `top = r.top + prev`, `bottom = r.bottom + prev`)가 탭바 상단(`barTop`)보다 위로 올라오고 동시에 `bottom > barTop - 12` 이면 → `transform: translateY(-(bottom - (barTop - 12))px)` 로 **탭바 위 12px**에 붙인다(그 전까지는 흐름 그대로 — 상품 선택 옵션을 덮지 않는다).
   - 흐름 위치가 탭바 위로 지나가면(`bottom ≤ barTop - 12`) transform 제거 → 원래 자리 복귀. 상품 화면을 벗어나거나 탭바가 숨으면(`opacity:0`·`pointer-events:none`·시트 열림·bookflow) `dodge=0` 으로 초기화.
2. **최하단 안전 여백 58px** — `.screen{padding-bottom:10px!important}` 옆에 v153 규칙 추가:
   `/* v153 · 상품 화면 바닥 여백 — 구매 카드가 탭바 위에서 안전하게 끝나도록 */#screen-product{padding-bottom:34px!important}`
   → 스크롤 최하단 카드–탭바 **58px**(360/390/430 동일).
3. **카톡 FAB 예방** — `.fab94` `bottom:calc(70px + env(safe-area-inset-bottom))` → `calc(84px + env(...))`. v94부터 `body.on-home #kakaoFab94{display:none!important}` 로 FAB 은 home 에서 노출되지 않지만, 다시 보일 경우에도 탭바(62+10) 위 12px 를 지키도록 값을 맞췄다.

### 실측 (Playwright Chromium, `v153_measure.json`)
- **360 / 390 / 430 × {1회권, 10회권} × {접힘, 펼침}** 4상태 × 각 최대 스크롤을 **5px 스텝으로 전수 스윕**(총 12조합): 카드·내부 버튼이 탭바 경계에 **걸쳐 잘린 상태 0건**, 최하단 카드–탭바 **58px**, 겹침 **0px²**.
  - 구분: 카드가 탭바 위쪽 경계를 넘어오면 위 12px 고정이 즉시 적용되고, 카드가 **완전히 탭바 뒤**(카드 top ≥ 탭바 top, 화면에 보이는 부분 0)로 지나가는 위치에서만 rect 가 탭바 뒤에 겹친다 — 불투명 탭바 뒤라 보이는 가림이 아니며 어떤 스크롤 앱에나 있는 통과 상태다(보임↔가림 경계에서 잘린 상태 0건 · 최하단·v152 캡처 상태 겹침 0).
- **v152 라이브 캡처 상태 그대로** 재현(게스트·10회권·`상품 정보` 만 펼침·`scrollIntoView block:center`): 카드가 **탭바 위 12px 고정** (390: dodge 114px · 360: 162px · 430: 70px), 겹침 **0px²**, 잘림 없음. 캡처 `v153_390_02_product_p10_pinned.png`.
- 최하단 캡처: `v153_390_01_product_p10_bottom.png` · `v153_360_01_product_p10_bottom.png` · `v153_430_01_product_p10_bottom.png` · `v153_390_03_product_p1_bottom.png` · `v153_390_04_product_p10_open_bottom.png` — 모두 카드가 탭바 위 58px 에 온전히 보인다.

## 2) 전 화면 하단 고정 CTA / 마지막 카드 / 토스트 ↔ 탭바·FAB 가림 0px² 교차 감사

**방법** — 실화면 좌표(Playwright, 360×780 · 390×844 · 430×932)로 각 상태의 **스크롤 최하단**에서
- 탭바: 게이트 `#gateTabbar147`, 고객 `nav.tabbar[data-mode="customer"]`, 선생님 `nav.tabbar[data-mode="therapist"]`, 관리자 `#adminSeg88`
- 토스트 `.toast.is-on`, 예약 시트 발 `#bookFoot103`·합계 바 `#bookTotalBar`
- 대상: 조작 요소(`button, a[href], input, select, summary, [role=button|radio|tab]`) + 카드(`.card, .teacher, .p101-buy, .p101-acc, .b101-card, .p94-card, .b101-cta, .b101-next`)
의 rect 교차 면적(px²)과, fixed/sticky 를 뺀 **마지막 리프 콘텐츠**와 탭바 상단 사이 여백을 측정했다.

**상태 26개 × 3폭 = 78측정 — 교차 0px², 전부 0건**
- 게이트: `gate`(게이트 탭바), `gate_sheet`(역할 선택 시트 열림) — 마지막 `사업자 정보 보기` 링크 끝 ↔ 탭바 **10px**
- 게스트: `home` 47 · `teachers` 36 · `booking` 134 · `product` 72~88px
- 고객: `home` 40 · `teachers` 34 · `booking` 134 · `journal` 34 · `mypage` 36~138 · `chat` 36~138 · `product_p10_open` 72~88px
- 예약 1~3단계(`#bookSheet101`): 탭바는 `body.bookflow101` 로 숨고, 본문 스크롤 영역(overflow-y:auto) + 하단 flex 발(`#bookFoot103`)·3단계 합계 바(`#bookTotalBar`)가 각자 줄로 배치 → 조작 요소·본문 겹침 **0** (390 캡처 `v153_390_06_book_step3.png`)
- 선생님 5탭: `tp-home` 34 · `tp-schedule` 34 · `tp-journal` 60~212 · `tp-settle` 40 · `tp-mypage` 34px
- 관리자 5탭: `today/sched/cs/settle` 191~343 · `tools` 56px
- 토스트: 고객 홈에서 토스트 표시 상태 — 토스트 `bottom: calc(96px + env)` ↔ 탭바 상단 772px(390) = **24px 간격, 겹침 0**. 카톡 FAB `#kakaoFab94` 은 home 에서 `display:none`(v94) → 가림 0. (`v153_390_07_home_toast.png`)
- 발견된 가림 0건 → 추가 수정 없음. (v153에서 바꾼 것은 탭바 위 구매 카드와 FAB bottom 84px 뿐이며, 나머지 화면의 하단 여백·고정 CTA는 v152 그대로 유지된다.)

## 3) 미사용 CSS 변수 6개 정리

`DESIGN-v152.md` §7 에 남긴 6개가 실제로 **정의만 있고 CSS·HTML·JS 어디에도 `var()` 참조가 없음**을 확인하고 정의 10회를 지웠다(테스트 계약 변수 `--bg-2 · --blue-deep · --shadow-hero · --sp-7` 는 유지).

| 변수 | 제거한 정의 | 위치 |
|---|---|---|
| `--gap-section` | 28px, 24px (2회) | :root 첫 묶음 · v7 묶음 |
| `--canvas-2` | #EDEFF3, #F2F4F6, var(--v7-bg-2) (3회) | :root 별칭 묶음들 |
| `--v11-card-raise` | 0 18px 38px -28px … | :root 그림자 |
| `--t-sec` | calc(17px * var(--fs-scale)) | html{ } (v63) |
| `--fs-page` | calc(23px * var(--fs-scale)) (2회) | :root 글자 토큰·v112 묶음 |
| `--grad-mint` | linear-gradient(180deg,#0B7A6B,#0A6E60) | :root 그라디언트 |

- 결과: 변수 고유 이름 **502**(508 − 6) · 정의 선언 **572회**(582 − 10) · CSS `var()` 미사용 23(v152 28) · 어디에도 미사용 **5개**(테스트 계약 4 + `--grad-mint` 제거로 참조가 끊긴 `--teal-fill-2` — v45 대비 계약이라 유지) · 미정의 **0**.
- 함께 갱신한 테스트 계약: v138 C4(미사용 5)·C6 · v139 D8 · v140 C8 · v35 AH5/AH12/AH15/AH18(`--fs-page`→`--fs-title`, `--grad-mint`·`--v11-card-raise` 제거) · v42 A5/A8 · v112 D1 · `e2e_chromium.py` 토큰 목록(`--fs-page`→`--t-h1`).

## 4) 신규 검증 & 문서

- **`tests/app.v153.test.js` (신규)** — 예산·버전, 미사용 변수 6개 제거 계약, 상품 카드 CSS·JS·동작(jsdom 에서 탭바/카드 rect 를 모의해 흐름→걸침(d=119px)→유지→복귀→화면 이탈 초기화 확인), 실측 `v153_measure.json`(상품 3폭·라이브 캡처 상태·교차 감사 26상태·토스트·예산), 캡처 9종, DESIGN-v153 기록. `qa_gate.py` `JSDOM_SUITES` 끝에 등록.
- **기존 테스트 리터럴 갱신** — v152→v153, index 2,731,224 / 95,016, CSS 537,876 / 20,124, 중괄호 5,677, CSS 주석 94, JS 주석 마커 712 (v152·v151 의 실측 json 블록은 보호).
- **캡처 10파일** `downloads/v153-shot/`: `v153_390_01_product_p10_bottom.png` · `v153_360_01_product_p10_bottom.png` · `v153_430_01_product_p10_bottom.png` · `v153_390_02_product_p10_pinned.png` · `v153_390_03_product_p1_bottom.png` · `v153_390_04_product_p10_open_bottom.png` · `v153_390_05_gate.png` · `v153_390_06_book_step3.png` · `v153_390_07_home_toast.png` + `v153_measure.json` (ok true · verdict 전부 true · 오류 0).
- **산출물**: `src/app.template.html` · `index.html` · `tests/app.v153.test.js` · `tests/qa_gate.py` · 테스트 계약 갱신 · `downloads/v153-shot/` · `DESIGN-v153.md`.

## 5) 검증 결과

- **jsdom** — `JSDOM_SUITES` 101개 스위트 전부 **0 실패** (`app.v153.test.js` 34/0 포함 · `app.v152.test.js` 38/0 · `app.v151.test.js` 51/0).
- **`app.test.js`** — 파트1 337 · 파트2 310 · 파트3 286 · 파트4 253 = **1,186 통과 / 0 실패**.
- **`format_scan_v51.py --gate`** — 어긋난 표기 **0건**.
- **`contrast_v45.py`** — light 4폭 **위반 0건**.
- **`e2e_chromium.py`(영향 흐름)** — base 402 · v35 82 · v93 52 · v65+v79 130 · v66 74 · v89+v112 102 · v98 59 = **901 통과 / 0 실패**.
- **실화면** — 상품 3폭 × 4상태 × 5px 스윕 잘림 0 / 최하단 58px, 전 화면 26상태 × 3폭 교차 0px².

## 6) 다음 버전에 남긴 것

1. **운영시간 문구 통일** — 기준 시간 대표님 확인 후 5곳 일괄(이번에도 그대로).
2. **index.html 여유 95,016B / CSS 여유 20,124자** — 다음 추가 전 예산(CSS ≥12,000자, index ≥30KB) 확인.
3. **카톡 FAB** — v94부터 home 에서 `display:none` 이라 실제 노출 0. 하단 84px 로 탭바 위 12px 는 맞춰 두었으나, 다시 노출할지(그리고 토스트와의 겹침)는 디자인 결정이 필요하다.
4. **`.p101-buy` 고정 판정은 JS(rAF)** — `scroll` 이벤트 없이 스크롤이 바뀌는 경우(예: `scrollIntoView`·`scrollTo`)는 `schedule` 을 부르는 click/class 감시로 잡지만, 아주 드문 스크롤 API 호출 뒤 첫 프레임 전 측정에서는 1프레임 늦을 수 있다(실사용·캡처 0건).

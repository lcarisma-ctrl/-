# 똑똑쌤 v148 — 뮤즈 P0 5건 + 개편안 핵심(무료 평가 일관·10회권 동기화)

- 기준: `work/ttokttok-v80` `main` v147(`2958e56`) → **v148**. `origin/gh-pages`(v145 라이브)는 건드리지 않는다.
- 범위: 뮤즈 `id: 134` P0 5건 전부 수정·실측 + `id: 137` 개편안 중 예산 내 안전 항목(무료 평가 일관·금액 줄바꿈 금지·탭바 가림 방지 유지) + `id: 134` P1 중 10회권 동기화.
- 실결제·실문자·실알림톡 0건(캡처 스크립트는 Toss 위젯을 스텁으로 막고 서버 응답을 가로채 `ok:true`만 돌려준다).

## 1) P0-1 예약 시트 1단계 스크롤 시 본문 검은 빈 화면

**원인 규명**
1. `#bookSheet101 .bsheet101-body.is-scrolled101{-webkit-mask-image:linear-gradient(180deg,transparent 0,#000 14px);mask-image:…}` — 스크롤 컨테이너(`overflow-y:auto`) 자체에 `mask-image`를 걸었다. iOS WebView/Safari의 GPU 합성 레이어에서 스크롤 중 마스크가 다시 래스터라이즈되며 본문이 검게 비는 전형적 패턴이다.
2. `.wstep.is-active{animation:tt56StepFwd .2s var(--ease-out) both}` — `animation-fill-mode:both`가 끝난 뒤에도 `transform`을 남겨 단계가 영구 합성 레이어가 되었고, 위 마스크와 겹쳐 페인트가 빠졌다.
3. `.bsheet101-body`의 구형 `-webkit-overflow-scrolling:touch` — 모바일 WebKit에서 합성 스크롤 레이어를 강제해 마스크 버그를 촉발한다.

**수정**
- `#bookSheet101 .bsheet101-body.is-scrolled101` 마스크 규칙 삭제. 머리 그림자(`.bsheet101-head.is-scrolled101{box-shadow…}`)만 유지하고, JS는 그대로 `body`·`head`에 `is-scrolled101`을 토글한다(v144 B3 계약 유지).
- `.wstep.is-active{animation:tt56StepFwd .2s var(--ease-out)}` — `both` 제거(애니메이션 종료 후 transform 레이어가 남지 않음).
- `.bsheet101-body`에서 `-webkit-overflow-scrolling:touch` 제거. `scroll-padding-top:12px;padding-bottom:28px` 유지.
- 참고: 헤드리스 Chromium에서는 수정 전에도 검정 픽셀 재현이 되지 않았다(모바일 WebKit GPU 합성의 문제). 그래서 수정 후 360/390/430에서 스크롤 상→중→하→상 4상태마다 `getComputedStyle(...).maskImage === "none"`·머리 그림자 토글·스크린샷 본문 영역 평균 밝기(>200)·검정 비율(0%)을 실측으로 고정했다.

**실측(v148_measure.json `checks.p01`)**: 360/390/430 모두 top·mid·bot·back `mask:"none"`, `blackFrac:0`, `meanLum` 231~248, `headScrolled` false→mid/bot true→back top 0. 컷: `downloads/v148-shot/v148_*_01_step1_top.png`, `…_01b_step1_mid.png`, `…_01c_step1_bot.png`, `…_01d_step1_back.png`.

## 2) P0-2 선생님 지원 오류 요약 시 이름·전화 입력칸 반쪽 찌그러짐

**원인**: `TtFormAlert`의 `anchorFor()`가 `.w95-two`(2열 이름·전화 격자) 안의 필드를 만나면 `.field`를 기준으로 상자를 끼워 넣어, 오류 요약 상자가 격자 셀 하나에 들어가 이름·전화가 반쪽 폭의 두 줄로 찌그러졌다(360에서 154px→한 줄 반쪽).

**수정**: `anchorFor()`가 `.field`보다 먼저 `.w95-two`를 찾아 그 격자 바깥(위)에 상자를 둔다. JS: `var g = el.closest && el.closest('.w95-two'); if (g) return g;`.

**실측(`checks.p02`)**: 360/390/430에서 상자 부모 `.form`·바로 다음 형제 `.w95-two`·상자 폭 = 격자 폭(286/316/356), 이름·전화 `t` 동일(같은 줄)·폭 동일(139/154/174). 컷: `downloads/v148-shot/v148_*_02_partner_error.png`.

## 3) P0-3 금액 `90,000원`이 `'90, / 000원'`으로 끊김

**수정**: v148 CSS에 금액 표기 전역 규칙을 추가했다 — `:is(.p94-price b, .p101-price b, .p101-price span, .p101-buy-sum b, .pass-price b, .pass-price s, .pass-per, #totalAmount, #bookTotalAmount, #bookTotalPer, #bookInfoPrice93, .pinfo93-price, .pinfo93-price small, .fp-row.is-total>b, .total b, .book-total .bt-main b, .book-total .bt-tag, .settle-amt, .settle-amt small, .settle-cell b, .rules-table td, .rules-table th, .adm-n, .adm-r, .trust-strip b, .sheet-price .sp-r, .ps97-price, .refund-amt b, .as81-total b, .vd-total b, .wallet-card b, #p101Sum, .t94-price b, .t94-pricebar b, .t94-pricebar span, .t94-price small){white-space:nowrap;font-variant-numeric:tabular-nums}`.

**실측(`checks.amount`)**: 360/390/430 각각 3단계·상품·10회권 선택 후·요금 규칙 시트에서 금액 텍스트 노드를 Range 단위로 쪼개 줄바꿈을 스캔 — 숫자 중간 줄바꿈 **0건**(`amount_wrap_step3/product/p10/rules` 모두 빈 배열). 핵심 금액 셀렉터 computed `white-space` 전부 `nowrap`(규칙표 `td` 포함). 컷: `v148_*_03_amount_product.png`, `v148_*_03b_amount_product_p10.png`, `v148_390_03c_rules_amount.png`.

## 4) P0-4 지역 상태 충돌 — '모집 중'인데 다음 활성 · 서울 강남에 경기 파주 추천

**원인**: 다음 버튼·2단계 안내·담당 목록이 서로 다른 기준을 봤다. 안내 문구는 시·도 공급 0을 알았지만 `validStep(1)`·`#bookNextFoot103`은 막지 않았고, `teachersForPick116()`(담당 선택 목록)은 지역으로 거르지 않고 `patientTeachers()` 전체를 보여 서울 강남에도 경기 파주 대표(임현수)가 추천됐다.

**수정(정책 일치)**
- `bookSupplyOf(prov)` — 같은 시·도에 활동 선생님이 있는지(`patientTeachers()` 기준)를 세는 단일 함수.
- `syncBookNextState()` — 1단계에서 `bk.province`가 있는데 `bookSupplyOf(bk.province) === 0`이면 `#bookNextFoot103`을 `disabled`·`aria-disabled="true"`·`.is-off`(회색)로 내린다. `syncBookScope()`·`syncStepMeta()`(단계 전환)에서 호출.
- `validStep(1)` — 모집 중 지역이면 토스트 `'서울은 선생님 모집 중이에요. 매칭 소식을 신청해 주세요.'`와 함께 1단계에 머문다(버튼 비활성 + 키보드/프로그램 클릭도 차단).
- 안내 문구 — 공급 0: `'OO은/는 선생님 모집 중이에요'` / `'지금은 이 지역에 활동 중인 선생님이 없어요. 매칭 소식을 신청하면 매칭되는 대로 연락드려요.'`(v82의 '예약은 그대로 진행할 수 있어요' 문구 폐기). 공급>0: `'OO은/는 바로 매칭할 수 있어요'` + 다음 활성.
- `teachersForPick116()` — `patientTeachers()`를 `t.regions`가 `bk.province`로 시작하는 선생님만으로 거른다. 공급 수와 목록이 같은 함수에서 나와 100% 일치. 목록이 비면 `'…에는 지금 활동 중인 선생님이 없어요. 매칭 소식을 신청해 주세요.'`. `#bookTeacher` 숨은 select(전체 15개)는 기존 계약(v116 F7/F8) 유지.

**실측**: 프로덕션(활동 선생님 = 경기 파주·고양 대표 1명) — 서울 강남 선택 시 제목 `서울은 선생님 모집 중이에요`, 다음 `disabled:true`·`aria-disabled:"true"`·`class:"d3-next is-off"`·배경 회색, 눌러도 1단계 유지. 경기 파주로 바꾸면 `경기는 바로 매칭할 수 있어요`·다음 활성 → 2단계 목록 `추천 배정` + `임현수 …` 2줄(서울 선생님 없음). devtools(샘플 포함)에서도 서울 강남 2단계 목록·선택 시트에 서울 선생님(박서준·정민아)만 나오고 경기 파주 대표·샘플은 0건. 컷: `v148_*_04_seoul_recruit.png`, `v148_390_04c_seoul_devtools_step2.png`. 측정: `checks.p04`, `checks.devtools`.

## 5) P0-5 예약 3단계 이름·동의가 비어도 결제 버튼이 활성처럼 보임

**수정**: `syncBookPayState148()` 추가.
- 완료 조건: `이름 2자 이상` + `연락처 숫자 9자 이상` + (`총액 0원` 또는 `결제수단 선택` 또는 Toss 결제 준비) + `약관 체크` + `전자 동의서 3종(consentSatisfied)`.
- 미완료: `#bookPayFoot103`·`#payBtn`에 `.is-off`(회색 배경 `--surface-3`, `--ink-2`, 그림자 없음) + `aria-disabled="true"`, 하단 버튼 위 `#bookPayHint148`(`role="status"`)에 `'이름 · 연락처 · 결제 수단 · 약관 동의 · 전자 동의서 미완료 — 마치면 결제할 수 있어요'`(부족한 항목만).
- 완료 즉시 `.is-off` 제거·`aria-disabled="false"`·힌트 숨김.
- `disabled` 속성은 쓰지 않는다 — 눌렀을 때 기존 `TtFormAlert` 검증·포커스 이동(v121 B9·v144 C20)을 유지하기 위해서다. 3단계가 아닐 때는 힌트를 숨긴다.
- 호출 지점: `updateTotal()`, `renderConsentCard()`, 이름·연락처 입력, 약관 체크, 결제수단 선택, `goStep`.

**실측(`checks.p05`)**: 360/390/430 모두 빈 상태 `is-off·aria-disabled true·힌트 노출`(이름·연락처·결제수단·약관·동의서), 이름→연락처→결제수단→약관→전자 동의서 순으로 힌트 항목이 줄고, 동의 완료 후 `is-off false·aria-disabled false·힌트 숨김·'동의 완료'`. 컷: `v148_*_05_step3_empty.png`, `v148_*_05b_step3_ready.png`.

## 6) 개편안(`id: 137`) 핵심 반영

- **무료 평가 예약이 요약·버튼·완료까지 무료·결제 없음으로 일관**: 새 고객 계정(`?auth=demo&…&fresh=1`) → `#bookCta101` → 경기 파주 → 3단계에서 회차권 `첫 1:1 방문 평가권`, 요금 미리보기 `결제 예정 금액 무료`, 새 결제수단 칸 `display:none`, 하단 버튼 `무료로 예약 완료` → 동의서 작성 후 클릭 → 완료 화면 요약 `회차권 첫 1:1 방문 평가권`·`결제 금액 무료`. 실측 `checks.p06.eval_360/390/430`, 컷 `v148_*_06_eval_step3.png`, `v148_*_06b_eval_done.png`.
- **금액 줄바꿈 금지** P0-3과 동일.
- **탭바 가림 방지** v147 셸 규칙 유지(변경 없음). v147 jsdom 58건·E2E v68 172건 통과.

## 7) P1-4 상품 10회권 선택 시 금액·기간·버튼 동기화

`#screen-product`에서 `10회권`(`[data-p101-opt="p10"]`)을 고르면 합계 `#p101Sum`뿐 아니라 상단 금액 `.p94-price b`(`900,000원`)·기간 `.p94-price span`(`VAT 포함 · 1회 60분 × 10회`)·제공 기간 `.p101-facts`(`결제일로부터 90일 이내 10회 방문`)·비회원 주 버튼 `#gateGuestBook93`(`10회권 구매하기 · 900,000원`)·회원 버튼 `#p94MemberBook`(`회원으로 10회권 구매`)이 함께 바뀐다. 10회권 상태에서 주 버튼은 `TT97.openPass()`(10회권 구매 시트)로 연결하고, 1회권으로 돌리면 모두 원복한다. 실측 `checks.p06[360|390|430]`, 컷 `v148_*_03b_amount_product_p10.png`.

## 8) 예산·불변

| 항목 | v147 | v148 | 상한/여유 |
|---|---|---|---|
| `index.html` | 2,822,873 B | **2,823,032 B** | 2,760KiB = 2,826,240 B (여유 **3,208 B**) |
| CSS | 548,570자 | **549,189자** | 558,000자 (여유 **8,811자**) |
| CSS 중괄호 | 5,830/5,830 | **5,832/5,832** | 균형 |
| `@media` | 183 | 183 | — |
| `font-size:` | 1,580 | 1,580 | — |
| border-radius 선언/토큰 | 905 / 699 | 905 / 699 | — |

- 예산 확보를 위해 JS 대형 주석 5덩어리(v79 OTP, v79 테스트 콘솔, v27 리마인드, v17 운영자 예약, v12 데이터 모델)를 기능 변경 없이 **3,195자 감량**했다.
- 고객센터 번호 `010-9218-8577` 2회 / `031-919-8577` 27회(26줄) 유지, `live_gsk_`·`live_sk_`·`service_role`·`SOLAPI` 0건, `live_gck_` 1곳 유지.
- `index.html` 상한이 매우 타이트해(여유 3,208B) 다음 버전도 인라인 주석·공백 정리가 필요하다.

## 9) 함께 고친 구형 테스트 계약

- 예산 리터럴 일괄 갱신(v130~v147 등 15개 스위트): CSS `548570→549189`, index `2822873→2823032`, 여유 `9430→8811`, `3367→3208`, 중괄호 `5830→5832`; v130~v136 여유 하한 `>= 9000→>= 8000`.
- **v78** — v82의 '모집 중이어도 예약은 진행' 정책을 v148 정책(모집 중 다음 비활성·1단계 유지·매칭 소식 안내)으로 갱신: B6 문구, C2~C7(제주 1단계 유지 → 서울 전환 시 활성 → 서울 강남 2단계 진입).
- **v124** — H/I/J/K 흐름이 프로덕션 모드에서 서울 강남을 쓰던 것을 배정 가능 지역 **경기 파주시**로 변경(서울은 모집 중으로 막힘). 57건 전부 통과.
- **v144 B2** — 스크롤 본문 `mask-image` 규칙이 사라진 것을 확인하는 계약으로 갱신(머리 그림자·패딩 유지, v148 주석 존재).
- **v98 V98-26** — 설정 시트 버전 표기 `/v147/ → /v148/`.
- **v147 A1~A5** — 현재 빌드 버전·예산만 v148 값으로 갱신(F2·G3의 v147 실측 파일·DESIGN-v147 참조는 역사 기록으로 유지).
- **app.test.js** — 버전 허용 목록(R1, V 섹션)에 `'v148'` 추가.
- v141(73)은 이 환경 메모리 상한 때문에 `--max-old-space-size=1800`으로 실행해야 OOM 없이 통과한다(변경 전과 동일한 환경 특성).

## 10) 검증 결과

- **jsdom**: `app.v148.test.js` 33/33 통과(H4 포함), qa_gate `JSDOM_SUITES`에 등록. 기존 95개 스위트(v32~v147) 전부 0 실패(v78·v124·v130~v136·v144·v147 갱신 후 재실행 포함, 0 실패).
- **app.test.js**: 4파트 전체 통과 — P1 337 / P2 310 / P3 286 / P4 253 (합 1,186, 0 실패). 이 셸의 1회 300초 상한 때문에 원본을 구간별 사본으로 나눠 실행해 모든 구간을 확인했다(A+B 152, C~E 70, F~I 115 / J+K 129, L+M 74, N+O 107 / P+Q 100, R+S 90, T+U 48, V 48 / W+X 59, Y+Z 78, AA+AB 100, AC 16 — v145 파트별 합계와 동일).
- **format_scan_v51.py --gate**: 화면 37곳 · 노드 1,541개 · 어긋난 표기 0건.
- **contrast_v45.py**: 375·768·1024·1280 모두 본문 대비 위반 0건 · UI 경계 <3:1 0건.
- **E2E Chromium(영향 흐름, 두 저장소 차단 모드)**: base 400 · v24 63 · v34 166 · v56 37 · v58 52 · v68 172 · v89 80 · v93 52 = **1,022 통과 / 0 실패**.
- **실화면 캡처·측정**: `downloads/v148-shot/` 38컷 + `v148_measure.json`(`ok:true`, 오류 0, 판정 p01·p02·p04·p05·amount·p06·devtools_region·budget 모두 true).

## 11) 산출물

- `src/app.template.html` → `index.html` (v148, 예산 상단 표)
- `tests/app.v148.test.js` 신규 · `tests/qa_gate.py` 등록
- 구형 테스트 갱신: `app.v78/v98/v124/v130~v136/v138~v147.test.js`, `app.test.js`
- `downloads/v148-shot/v148_measure.json` + 38 PNG(360/390/430 P0 1~5·상품 10회권·무료 평가 완료)
- 이 문서 `DESIGN-v148.md`

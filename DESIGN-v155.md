# 똑똑쌤 v155 — P0 전수 마감(면허 심사·보험 게이트 · 주소 동·호수 마스킹 · 카카오 우편번호 교체 · 지역 판정 정합성 · 예시/내부 정산 정리 · 뮤즈 P0 버그)

기준: `main` v154(`ac3f48d`) → v155. 라이브 `gh-pages`(`cbb9bb3`, v154)는 건드리지 않았다(완료 보고 후 메인에서 배포).
실결제·실문자·실알림톡 0건(캡처·검증 모두 토스 스텁 · sslip 요청 가로채기 · 결제창 호출 없음). `TT_PAY_CONFIG.mode === 'live'` 코드·상품(`p1` 90,000원 · `p10` 900,000원+45,000P)은 그대로 두고 UI/게이팅으로만 차단했다.
호칭은 `작업치료사` / `물리·작업치료사` 그대로(`재활치료사` 0건). 운영시간 문구 5곳과 전화번호(`031-919-8577` · `010-9218-8577` · `070-8064-0647`)는 대표님 결정 대기 중이라 그대로 두었다(031 개수 27회·26줄 유지).

| 항목 | v154 | v155 | 상한/기준 |
|---|---|---|---|
| index.html | 2,732,603 B (여유 93,637) | **2,751,429 B (여유 74,811)** | 2,826,240 B · 여유 ≥30KB |
| CSS | 538,435자 (여유 19,565) | **538,987자 (여유 19,013)** | 558,000자 · 여유 ≥12,000 |
| CSS 중괄호 | 5,683 / 5,683 | **5,690 / 5,690** | 균형 |
| `@media` | 181 | **181** | ≤190 |
| `font-size:` | 1,541 | **1,542** | — |
| border-radius 선언 / 토큰 | 866 / 666 | **866 / 666** | — |
| CSS 주석 | 95 | **96** (v155 1) | 계약 주석 보존 |
| JS/HTML `/*` 마커 | 715 | **733** (v155 18) | ≤750 |
| CSS 변수 고유 이름 / 선언 | 502 / 572 | **502 / 572** (변동 없음) | 미사용 5 그대로 |
| 정적 인라인 style | 200 | **199** (규칙 표·우편번호 레이어를 클래스로 회수) | ≤200 |

## 1) [대표님 승인] 면허 심사·배상책임보험 준비 중 → 예약·결제 차단, 상담 신청·오픈 알림만

- 단일 게이트: `TT_INSURANCE_READY155 = false`(보험 가입 완료 시 true) + `teacherReady155(t)`(면허·신원 `verified` & 경력 실패 아님) → `bookGateOpen155()`. 현재 대표(임현수)는 `verification` 이 모두 `pending` → 프로덕션에서는 **항상 닫힘**. 개발 도구(`__TT_DEVTOOLS__ === true`)는 기존 계약·검증 스위트를 위해 그대로 통과.
- 진입점 전부 차단: `startBooking()` · `startGuestBook93()` · `openBookFlow101()` · `goStep(3)` · `validStep(2)` · `#payBtn` 클릭 · `TT97.openPassSheet()` → 닫혀 있으면 **`#consult155Sheet`(상담 신청 · 오픈 알림)** 만 연다. 2단계 안전망(`#bookGateStep155`, 다음 버튼 비활성).
- 상태 문구 일치(프로덕션, `applyBookGate155()` — 부팅·탭 전환·목록/상세 렌더마다 적용):
  - 홈: `#homeGateNotice155` 배너 + `#homeCta103`·`#homeBookBtn`·`.hs97-cta`·`[data-book]` → '상담 신청하기' / '상담 신청 · 오픈 알림 받기'
  - 찾기: 카드 예약 버튼 `[data-tbook97]` → '상담 신청'
  - 상세: `#teacherGate155` 한 줄 추가(기존 '면허 확인: 심사 진행 중 · 배상책임보험: 가입 준비 중' 표시 유지), `#sheetBook` → '상담 신청'
  - 상품: `#gateGuestBook93` → '상담 신청 · 오픈 알림 받기'(p1/p10 공통), `#p94MemberBook` → '로그인 · 가입하기', `#p94GateNote155` 안내 노출(중복 문구 `#p94Fine154` 는 숨김)
- 상담 시트 `#consult155Sheet`: 연락처 검증(`TtModel.formatPhoneKR`/`isCompletePhone`) → `PHONE_KEY` 저장 + `addNotice('consult155|' + 번호)`(이 기기 저장만, 실제 문자 발송 없음) · '전화로 상담하기' → `openCallSheet()`.
- 상세 본문은 상담 시트·게이트 안내에서 "선생님 면허 확인과 배상책임보험 준비가 끝나면 예약·결제를 열어요"로 고객에게 그대로 설명한다.

## 2) [대표님 승인] 사업장 주소 동·호수 노출 제거

- `, 111동 4603호` 6곳 전부 제거(약관 시트 `#gateBizInfo`·`#faqBizInfo`, 상품 `p94-biz`, 홈 `#homeBiz93`, `TT_BUSINESS.address`, 설정 주소 placeholder).
- 노출은 `경기도 파주시 와석순환로515번길 10` 수준까지. HTML 전체 `111동`·`4603` **0건**.

## 3) 카카오 우편번호 교체 + 빈 새 탭·주소↔시군구 불일치 수정

- 스크립트 URL: `https://t1.daumcdn.net/...` → **`https://t1.kakaocdn.net/mapjsapi/bundle/postcode/prod/postcode.v2.js`**(카카오 공식 공지: 2026-12-20 기한, 도메인만 교체). `t1.daumcdn.net` 잔존 0건. 생성자는 `kakao.Postcode` 우선, 없으면 `daum.Postcode`.
- 새 창/새 탭을 여는 `.open()` 대신 **앱 안 레이어 `#postcodeLayer97` 에 `embed()`** — 빈 새 탭·탭 무응답 제거. 닫기 버튼 `#postcodeClose97`.
- 주소 선택 시 `roadAddress + bname`(중복 시 bname 생략) → `input` 이벤트 → 기존 `applyAddrRegion144` 가 시·도·시군구를 자동 선택.
- **불일치 경고**: `#bookAddrMismatch155` — 주소에서 읽힌 지역과 손으로 고른 방문 지역이 다르면 `주소의 지역(…)과 고른 방문 지역(…)이 달라요…` (blocking 없이 경고 표시, `syncRegionLine101`·주소 입력·시군구 변경마다 갱신).

## 4) 지역 판정 정합성 — 고양·파주만 '바로 매칭 가능'

- `regionMatch(province, district)` 를 **시·군·구 단위**(`teacherDistrictIdsOf` ∩ `TtModel.regionIdOf`)로 계산. 예전에는 시·도에 1명만 있으면 경기 7개 시·군·구 전부 '바로 매칭 가능'(+ 인원 1명)으로 보였다.
- `bookSupplyOf(prov, district)` 도 시·군·구 단위로 — 예약 1단계 `#bookScopeNote`·다음 버튼·2단계 안내가 같은 기준을 쓴다. 제목에 선택 지역명 표시(`경기 파주시는 바로 매칭할 수 있어요` / `경기 성남시 분당구는 선생님 모집 중이에요`).
- 실측(390·프로덕션): 7곳 중 **고양시 일산동구·파주시만 '바로 매칭 가능'(선생님 1명)**, 성남시 분당구·용인시 수지구·수원시 영통구·부천시·남양주시는 **'모집 중'**(활동중 문구 없음).

## 5) 예시·임시 데이터 · 4/8/12회권 잔재 · 내부 정산 정보 정리

- **시드 노출 차단**: 프로덕션에서 지역 모달 `#regionGo` 가 가입·로그인 없이 `setRole('customer')` 로 바꿔 시드(박서준 · 8회권 5/8 · 현수님 홈 · 기록 수치)를 보여 주던 경로를 막았다 → 가입 전에는 **guest(둘러보기)** 로 남아 선생님 목록만 본다(가입 고객·devtools·TEST_MODE 는 그대로). 시드 계약(`seedAccount` 등)은 v134 테스트와 함께 그대로 유지.
- **요금·이용 규칙(`TT_RULES`) 전면 고객용 재작성**: §2 선생님 정산 기준·`gradeTable`(기본 수당 60/70/80,000 · 수수료 15,000 · 운영·결제 5,000 · 인센티브)·§3 우수 치료사 인센티브·§5 선생님 포인트/출금/예치금·§6 4/8/12 단골표·선생님 유지 보상·§7·§8 수당 문구·footer '결제·정산' → **0건**. `pointTable` 1회권(적립 없음)·10회권(5%). `shareText` 내부 수당/수수료 제거. 가격표는 `점` 스크롤 래퍼 `.rules-scroll155`.
- 10회권 구매 시트 `#pass97Sheet`·상품 안내의 '선생님 수당 회당 70,000원' 제거. FAQ(GUARDIAN_PASS_GUIDE · 가격 · 회차권 답변) `4·8·12회권` → `1회권·10회권`(10회권 900,000원·45,000P). 예시 이름 placeholder `예: 박서준` → `예: 홍길동`.

## 6) 뮤즈 P0 버그 수정

1. **예약 모달 닫은 뒤 투명 레이어** — `closeBookFlow101()` 이 `syncBodyState()` 호출 안 해 `body.sheet-open` 이 남고 `body.sheet-open nav.tabbar{opacity:1;pointer-events:none}` 이 상단 메뉴를 막았다. → `openBookFlow101()`·`closeBookFlow101()` 에서 `syncBodyState()`, 닫을 때 합계 바/`show-book-total`/`has-total` 정리, CSS 리셋 규칙에 `pointer-events:auto` 추가.
2. **예약 진입 시 테스트 주소·허리·10:30 미리 선택** — 저장된 초안을 `startBooking` 이 말없이 `applyBookingDraft` 하던 것 제거. 이제 빈 1단계로 열고 초안이 실제 진행분이면 `#bookResume`('작성 중이던 예약 · 이어서 작성') 로만 고르게 한다. `hasBookingProgress()` 에서 상품(passId)만 있는 빈 화면 제외(빈 초안 저장 방지).
3. **선생님 직접 골라도 요약 '추천 배정'** — `[data-tp101]` 클릭 즉시 `bk.teacherId=id` 동기화 + `renderSummary` 가 `bookTeacher.value` 도 보고, `teacherName()` 이 patientTeachers fallback.
4. **3단계에서 요금 규칙 닫으면 예약 초기화** — `#rulesSheet` 가 대화상자 판정(`a11yAllDialogs`·`a11yTopDialogEl`)에서 빠져 예약 시트가 열린 동안 `inert` 가 걸려 닫기 탭이 백드롭(`#bookSheet101`)에 떨어졌다. → `.rules-sheet` 를 대화상자로 포함, `TT_RULES.open/close` 에서 `a11ySyncBackground()`, `DIALOG_ORDER`·`topOpenDialog`·`closeDialogById`(#rulesSheet → `TT_RULES.close()`).
5. **설정 안 고객센터 문의 창이 뒤에 깔림** — 겹친 앞단 시트에 `is-top155`(z-index `calc(var(--z-front) + 5)` / `calc(var(--z-front-sheet) + 5)`) — `openSheetEl` 이 앞 시트 위에 열 때 자동 부여, `closeSheetEl` 제거.
6. **홈/내 정보 프로필 무반응** — `#mpProfile97`·`#tp97Profile`·`#tp97Name` 이 `preventDefault()` 만 하던 것 → 설정(`#mpSettings`) 시트 열기.
7. **찾기 빈 결과 제안 칩** — `[data-pop94]` 클릭 시 `teacherQuery` 와 `#homeSearch` 값·지우기 버튼까지 비운다.
8. **`#admin` 해시** — 둘러보기(guest) 안내 문구를 운영 콘솔 전용으로, guest 는 가입 시트를 띄우지 않음(홈 유지).
9. **카카오 로그인 뒤로가기 버튼 굳음** — `pageshow(persisted)`·`visibilitychange`·`focus` 에서 `KAKAO98.busy` 해제 + `#suKakao` 활성 복구. `.kk98-btn:disabled{opacity:.55}` 외형 추가.
10. **날짜 상대 표기** — 일요일 스킵으로 idx 가 밀려 하루씩 틀리던 것을 `dateRel155(iso)`(실제 날짜 차이)로 계산.

## 7) 검증

- `tests/app.v155.test.js` 신규(정적 + jsdom 프로덕션/devtools) · `qa_gate.py` `JSDOM_SUITES` 등록.
- `downloads/v155-shot/` — `v155_390_01_gate_biz_masked.png` · `_02_region_modal` · `_03_teacher_pending_consult` · `_04_product_p10` · `_05_book_closed_clickable` · `_06_consult_sheet` · `_07_home_gate_notice` · `v155_measure.json`(ok true).
- 기존 계약 업데이트(v155 에서 프로덕션 예약이 게이트로 바뀐 흐름은 devtools 검증 모드로 고정): v142(I 규칙·J3 초안 제안) · v148(E 지역·공급) · v149(D·F) · v152(D·A6) · v154(C) · v124(H/I/J/K) · v125(DEMO·C7) · v127(E) · v129(E) · v131(F) · v132(E) · v144(C9~C20) · v146(C7 주소 마스킹) · v151/v153 A6(예산) · v82(V82-41~45 고객용 규칙) · v80 V80-22 · v38 DF10 · v42 A21 · v120 A3(시트 41) · v130 B4.

## 8) v156 후보 (남은 항목)

- **선생님 지원 폼 잔여**: 잘못된 이메일 통과, 서울 8개 구·부산 4개 구만 선택 가능(전국 시·군·구), 일요일 없음, 면허번호 `abcd`·취득연도 2099 통과, 서류 업로드가 토글, 필수 약관 체크해도 빨간 오류 잔류, 새로고침 시 임시저장 없음, 설정 모드 전환에 선생님/관리자 전환 없음.
- **디자인 상세(뮤즈 188)**: 고정 헤더·푸터·검은 가격 바 콘텐츠 잘림/페이드, 토스트 폭·닫기, 360px 달력 셀 41px(터치<44), 하단 링크 터치 높이 18px, 9~11px 라벨/본문 14~15px 상향, 상품 이미지 얼굴 없는 몸통, 둘러보기 3단 고정 헤더 128px.
- **날짜 '오늘' 칩 상시 노출** 검토(현재 프로필에서 고른 오늘만 extra 칩).
- 운영시간 문구 5곳 · 전화번호(031-919-8577 / 070-8064-0647) 대표님 결정 반영.

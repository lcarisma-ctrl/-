/* 똑똑쌤 v94 — 홈다운 첫 화면 · 4탭(채팅) · 카카오 FAB · 상품 페이지 · 선생님 검색 재설계
   실행: cd tests && node app.v94.test.js */
'use strict';
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const ROOT = path.dirname(__dirname);
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style[^>]*>([\s\S]*?)<\/style>/) || ['', ''])[1];

let pass = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) { pass++; console.log('  ✓ ' + name); }
  else { fails.push(name + (detail !== undefined ? ' :: ' + detail : '')); console.log('  ✗ ' + name + (detail !== undefined ? ' :: ' + detail : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function boot() {
  const dom = new JSDOM(HTML, {
    beforeParse(window) { window.__TT_DEVTOOLS__ = true; },
    runScripts: 'dangerously', pretendToBeVisual: true,
    url: 'http://localhost/?auth=demo&intro=0&skipTutorial=1'
  });
  const errors = [];
  dom.window.addEventListener('error', (e) => errors.push(String(e.message || e)));
  await new Promise((res) => {
    const t0 = Date.now();
    (function wait() {
      if (dom.window.__ttokttokBooted || Date.now() - t0 > 8000) return res();
      setTimeout(wait, 40);
    })();
  });
  await sleep(260);
  return { window: dom.window, doc: dom.window.document, errors };
}

function H(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (!el) throw new Error('click target missing'); el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, text };
}

(async () => {
  ok('V94-01 meta v94', /<meta name="app-version" content="v158">/.test(HTML));

  const A = await boot();
  const a = H(A.window, A.doc);
  ok('V94-02 부팅 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));

  /* ── 1) 첫 화면(게이트) = 홈다운 구성 · 가격 없음 ─────────────── */
  const gate = a.$('#entryGate');
  ok('V94-03 첫 화면이 앱 홈 구조(로고·지역·인사·예약 CTA·v147 바로가기 3칸)', !!gate &&
    !!a.$('#gateLogo') && !!a.$('#gateRegionBtn') && !!a.$('#gateTitle') && !!a.$('#gateCta') &&
    a.$$('#entryGate .g94-q').length === 3 && !a.$('#g94QuickBook'));
  ok('V94-04 첫 화면에 90,000원 가격 표기 없음', !/90,000원/.test(a.text(gate)) && !/90,000원/.test(gate.innerHTML));
  ok('V94-05 상품 카드·구매 버튼은 첫 화면에서 빠짐', !a.$('#entryGate #gateProd93') && !a.$('#entryGate #gateGuestBook93'));
  ok('V94-06 신뢰 문구 2종 유지(수케어 0)', /10-2490501/.test(a.text('#gateTrust92')) &&
    /지식경제부/.test(a.text('#gateTrust92')) && !/수케어/.test(HTML));
  ok('V94-07 사업자 정보 첫 화면 유지', /225-05-54959/.test(a.text('#gateBizInfo')) && /2026-경기파주-4962/.test(a.text('#gateBizInfo')));

  /* ── 2) 상품 페이지 — 1탭 도달 · 토스 심사 항목 ───────────────── */
  a.click(a.$('#gateProductLink94'));
  await sleep(80);
  const prod = a.$('#screen-product');
  ok('V94-08 첫 화면에서 상품 페이지로 1탭', !!prod && prod.classList.contains('is-active'));
  ok('V94-09 상품 페이지 필수 항목', /1:1 방문 운동 60분 프로그램/.test(a.text(prod)) && /90,000원/.test(a.text(prod)) &&
    /90일 이내/.test(a.text(prod)) && /취소·환불/.test(a.text(prod)) && /225-05-54959/.test(a.text(prod)) &&
    /제 2026-경기파주-4962 호/.test(a.text(prod)) && /이동비 0원/.test(a.text(prod)));
  ok('V94-10 상품 페이지 비회원·회원 CTA', !!a.$('#gateGuestBook93') && !!a.$('#p94MemberBook'));
  a.click(a.$('[data-product-back94]'));
  await sleep(60);
  /* v147 · 첫 화면에서 연 상품 안내의 '뒤로'는 둘러보기·고객 홈이 아니라 첫 화면(시작 화면)으로 */
  ok('V94-11 뒤로 가면 시작 화면으로(v147)', a.$('#entryGate').classList.contains('is-open') && !!a.$('#entryGate .gate-inner') && !a.$('#screen-home').classList.contains('is-active'));

  /* ── 3) 하단 탭바 4개 + 채팅 ─────────────────────────────────── */
  a.click(a.$('[data-login="customer"]'));
  await sleep(240);
  const tabs = a.$$('.tabbar[data-mode="customer"] .tabbtn');
  const visible = tabs.filter((b) => !b.classList.contains('is-legacy94') && !b.hidden);
  ok('V94-12 v119 고객 탭바는 홈·선생님·예약·기록·내 정보 5개', visible.length === 5 &&
    visible.map((b) => b.getAttribute('data-tab')).join(',') === 'home,teachers,booking,journal,mypage');
  /* v119 · 채팅은 탭이 아니라 예약 상세·담당 선생님 화면 시트에서 연다(화면은 딥링크용으로 남김) */
  ok('V94-13 채팅·일지는 탭이 아니라 딥링크·시트로 연다', !a.$('.tabbtn.is-active[data-tab="chat"]') && !!a.$('#screen-chat') && !!a.$('.tabbtn[data-tab="journal"]'));
  /* v119 · 탭 버튼이 없으므로 앱 내부 이동 훅으로 화면을 연다 */
  A.window.__ttokNav.go('chat');
  await sleep(120);
  /* v102 · 채팅 탭은 담당 선생님 1:1 대화만 — 카톡·상담 접수·공지는 내 정보 > 고객센터로 옮겼다. */
  ok('V94-14 채팅 탭이 열리고 담당 선생님 1:1 목록만 남는다', a.$('#screen-chat').classList.contains('is-active') &&
    !!a.$('#chat97People') && !a.$('#screen-chat .chat94-kakao') && !a.$('#chat94Threads') && !a.$('#chat94Notices') &&
    !a.$('#screen-chat [data-cs-open]'));
  ok('V94-15 채팅 탭에서는 카톡 FAB을 숨긴다', a.$('#kakaoFab94').hidden === true);

  /* ── 4) 카카오 FAB ─────────────────────────────────────────── */
  a.click(a.$('.tabbtn[data-tab="home"]'));
  await sleep(100);
  const fab = a.$('#kakaoFab94');
  ok('V94-16 홈에서 FAB이 보이고 카카오 채널로 연결', !!fab && fab.hidden !== true &&
    fab.getAttribute('href') === 'https://pf.kakao.com/_RiTxmX/chat' && fab.getAttribute('aria-label') === '카카오톡 상담');
  ok('V94-17 홈 본문에는 카톡 버튼이 없다', !a.$('#homeSimple81 .h82-consult') && !a.$('#homeSimple81 .h82-cbtn'));

  /* ── 5) 홈 구성 — 2×2 바로가기 · 가격 없음 · 상품 링크 ─────────── */
  /* v99 · 바로가기는 두 칸 — 방문 예약은 위 큰 버튼이, 상담은 채팅 탭·FAB이 맡는다 */
  ok('V94-18 홈 바로가기 한 칸(찾기는 탭)', a.$$('#homeSimple81 .h81-quick .h81-q').length === 1 &&
    /내 예약·10회권/.test(a.text('#homeSimple81 .h81-quick')));
  ok('V94-19 홈에 90,000원 가격 없음', !/90,000원/.test(a.text('#homeSimple81')));
  ok('V94-20 홈에 상품 페이지 1탭 링크', !!a.$('#screen-home .h94-productline [data-go="product"]'));

  /* ── 6) 선생님 검색 재설계 ─────────────────────────────────── */
  a.click(a.$('.tabbtn[data-tab="teachers"]'));
  await sleep(520);
  ok('V94-21 상단 고정 검색바·단일 드롭다운(#searchResults, v151 통합)', !!a.$('#teacherSearchWrap94') && !!a.$('#homeSearch') &&
    !!a.$('#searchResults') && !a.$('#teacherSug94') && !!a.$('#teacherSearchClear94'));
  const total = a.$$('#teacherList .teacher').length;
  const input = a.$('#homeSearch');
  input.dispatchEvent(new A.window.Event('focus'));
  await sleep(40);
  ok('V94-22 입력 전에는 추천 검색어 칩(단일 패널 #searchResults)', a.$('#searchResults').classList.contains('is-open') && a.$$('#searchResults [data-s94-q]').length >= 4);
  input.value = '박';
  input.dispatchEvent(new A.window.Event('input', { bubbles: true }));
  await sleep(320);
  ok('V94-23 입력하면 자동완성(선생님 이름)', a.$('#searchResults').classList.contains('is-open') && /박서준/.test(a.text('#searchResults')), a.text('#searchResults').slice(0, 60));
  input.value = '박서준';
  input.dispatchEvent(new A.window.KeyboardEvent('keydown', { bubbles: true, key: 'Enter' }));
  await sleep(420);
  ok('V94-24 엔터 없이도 결과가 좁혀진다', a.$$('#teacherList .teacher').length < total && a.$$('#teacherList .teacher').length >= 1,
    total + '→' + a.$$('#teacherList .teacher').length);
  a.click(a.$('#teacherSearchClear94'));
  await sleep(300);
  ok('V94-25 지우기 버튼 → 전체 복귀', a.$$('#teacherList .teacher').length === total && a.$('#homeSearch').value === '');

  /* 필터 시트 — select 없이 칩·시트 */
  ok('V94-26 찾기 화면에 <select> 없음', a.$$('#screen-teachers select').length === 0);
  a.click(a.$('#teacherFilterBtn94'));
  await sleep(80);
  ok('V94-27 필터 버튼 → 바텀시트', a.$('#teacherFilterSheet94').classList.contains('is-open'));
  a.click(a.$('#tf94Years [data-f94-years="15"]'));
  await sleep(60);
  const n15 = a.$$('#teacherList .teacher').length;
  ok('V94-28 경력 15년+ 필터가 결과에 반영', n15 >= 1 && n15 <= total, String(n15));
  ok('V94-29 결과 보기 버튼에 결과 수', /결과 \d+명 보기/.test(a.text('#tf94Apply')));
  a.click(a.$('#tf94Apply'));
  await sleep(200);
  ok('V94-30 적용하면 시트가 닫히고 배지·적용 칩 표시', !a.$('#teacherFilterSheet94').classList.contains('is-open') &&
    a.$('#teacherFilterCount94').hidden === false && a.$('#teacherApplied94').hidden === false &&
    /경력 15년\+/.test(a.text('#teacherApplied94')));
  a.click(a.$('[data-s94-clear="all"]') || a.$('[data-s94-clear="years"]'));
  await sleep(300);
  ok('V94-31 모두 지우면 전체 복귀', a.$$('#teacherList .teacher').length === total && a.$('#teacherApplied94').hidden === true);

  /* 0건 상태 */
  a.click(a.$('#teacherFilterBtn94'));
  await sleep(60);
  a.click(a.$('#tf94Years [data-f94-years="15"]'));
  a.click(a.$('#tf94Days [data-f94-day="일"]'));
  a.click(a.$('#tf94Apply'));
  await sleep(250);
  ok('V94-32 결과 0건이면 조건 줄이기 안내·인기 칩·초기화', !!a.$('#teacherEmpty94') &&
    /조건을 줄이면/.test(a.text('#teacherEmpty94')) && !!a.$('#teacherEmptyReset94') &&
    a.$$('#teacherEmpty94 [data-pop94]').length >= 2);
  a.click(a.$('#teacherEmptyReset94'));
  await sleep(280);
  ok('V94-33 0건에서 초기화하면 다시 보인다', a.$$('#teacherList .teacher').length === total);

  /* 증상 칩 */
  a.click(a.$('#teacherFilters [data-cat="parkinson"]'));
  await sleep(260);
  ok('V94-34 파킨슨 칩 → 해당 선생님만', a.$$('#teacherList .teacher').length >= 1 &&
    a.$$('#teacherList .teacher').length < total && /박서준|정민아/.test(a.text('#teacherList')));
  a.click(a.$('#teacherFilters [data-cat="all"]'));
  await sleep(240);

  /* ── 7) 상세 시트 — 가격·구역 바로가기·예약 슬롯 ───────────────── */
  a.click(a.$('#teacherList [data-teacher-open]'));
  await sleep(420);
  const body = a.$('#teacherSheetBody');
  ok('V94-35 시트에 가격·구역 바로가기', /90,000원/.test(a.text('.t94-pricebar')) && a.$$('.t94-jump [data-ts94]').length === 3);
  ok('V94-36 예약 가능 시간 버튼(가까운 3개)', a.$$('#teacherSlots94 [data-book-slot]').length >= 1 &&
    a.$$('#teacherSlots94 [data-book-slot]').length <= 3);
  ok('V94-37 기존 검증·자격·후기 블록 유지', !!a.$('#teacherTrust90') && !!a.$('#teacherGradeBlock82') &&
    !!a.$('#teacherReviews94') && /q-net\.or\.kr/.test(body.innerHTML));
  const slot = a.$('#teacherSlots94 [data-book-slot]');
  const slotVal = slot.getAttribute('data-book-slot');
  a.click(slot);
  await sleep(260);
  ok('V94-38 슬롯을 고르면 예약 1단계로 (선생님·시간 준비)', a.$('#screen-booking').classList.contains('is-active') &&
    /^1/.test(a.text('#bookStepCount')) && A.window.__ttokttokModel.bookingFormState().teacherId === 'park', JSON.stringify(slotVal));

  /* ── 8) 톤·토큰 ─────────────────────────────────────────── */
  ok('V94-39 새 UI는 토큰만(색·글자 크기 리터럴 없음)', (function () {
    const i = STYLE.indexOf('V94-1');
    if (i < 0) return false;
    /* v107 · v107 섹션(107. v107)은 자기 토큰을 따로 정의한다 — 이 버전의 절만 본다 */
    const _end = STYLE.indexOf('107. v107');
    const tail = STYLE.slice(i, _end > i ? _end : undefined);
    return !/#[0-9A-Fa-f]{6}/.test(tail) && !/font-size:\s*[\d.]+px/.test(tail);
  })());
  ok('V94-40 44px 터치 계약(탭바·FAB)', /\.tabbar \.tabbtn\{ min-height:0;height:62px/.test(STYLE) && /\.fab94\{[^}]*width:56px;height:56px/.test(STYLE));

  console.log('\n=== v94 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
})().catch((e) => { console.error('FATAL', e); process.exit(1); });

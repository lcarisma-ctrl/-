#!/usr/bin/env node
/*
 * 똑똑쌤 v93 — 수케어 표기 제거 · 토스 심사용 상품·비회원 결제 · 선생님 달력 일정 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v93.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 똑똑쌤 화면·코드 어디에도 '수케어'가 없다. 신뢰 문구는 허용 2개(특허·국책 R&D)만.
 *   · 첫 화면에서 상품(이미지·금액·상세·서비스 제공 기간·환불)과 비회원 예약·카드결제를 바로 찾는다.
 *   · 예약·결제 화면에 서비스 제공 기간·취소·환불이 모달 없이 상시 보인다.
 *   · 공개 화면에 개인 간 중개(C2C)·수수료 배분처럼 읽히는 문구가 없다. 홈 하단에 사업자 푸터.
 *   · 선생님 일정 = 월간 달력(예약·대기·휴무 점) + 날짜 탭 → 그날 상세 + 마감(휴무·시간대).
 *   · 불변: 90,000 / 70,000 / 22.2% / 시드 TT-261021-7302 / 사업자 225-05-54959.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const CSS = /<style>([\s\S]*?)<\/style>/.exec(HTML)[1];

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(opts) {
  const o = opts || {};
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      w.__TT_DEVTOOLS__ = true;
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.seed) Object.keys(o.seed).forEach((k) => w.localStorage.setItem(k, o.seed[k]));
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(40);
  await sleep(200);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => { const el = (typeof s === 'string' ? $(s) : s); return el ? String(el.textContent || '').replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, text };
}
const pad2 = (n) => (n < 10 ? '0' : '') + n;
const todayIso = () => { const d = new Date(); return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()); };
const addDays = (iso, n) => { const p = iso.split('-').map(Number); const d = new Date(p[0], p[1] - 1, p[2] + n); return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()); };

(async () => {
  /* ── 0) 정적 계약 ─────────────────────────────────────────────── */
  ok('V93-01 meta v93', /<meta name="app-version" content="v157">/.test(HTML));
  ok('V93-02 앱 전체에 수케어 0건(코드·주석 포함)', HTML.indexOf('수케어') === -1, HTML.indexOf('수케어'));
  ok('V93-03 허용 신뢰 문구 2개', /특허 제10-2490501호 보유/.test(HTML) &&
    /지식경제부\(현 산업통상자원부\) 국가 R&D 사업 연구원 출신이 직접 개발/.test(HTML));
  ok('V93-04 금지 표현 없음(방문재활 허가·지정·인증 기관·국내 최초)',
    !/경기도 방문재활 허가/.test(HTML) && !/지정\s*방문재활/.test(HTML) && !/인증\s*방문재활\s*기관/.test(HTML) && !/국내 최초/.test(HTML));
  ok('V93-05 상품 페이지(이미지·금액·제공 기간·환불)',
    /id="screen-product"/.test(HTML) && /assets\/hero-v62\.jpg/.test(HTML) && /90,000원/.test(HTML) &&
    /90일 이내 1회/.test(HTML) && /방문 24시간 전/.test(HTML));
  ok('V93-06 상품 페이지 비회원 예약·카드결제 버튼', /id="gateGuestBook93"[^>]*>비회원으로 바로 예약 · 카드결제/.test(HTML));
  const gateBlock = (HTML.match(/<div class="gate gate64 gate68 g94"[\s\S]*?<!-- v64 · 로그인/) || [''])[0];
  ok('V93-06b 첫 화면 게이트에는 가격·상품 카드가 없다', gateBlock.length > 1000 &&
    !/id="gateProd93"/.test(gateBlock) && !/gprod93/.test(gateBlock) && !/90,000원/.test(gateBlock));
  ok('V93-07 상품 상세 시트(제공 기간·환불·판매자)', /id="productSheet93"/.test(HTML) &&
    /id="productSum93"/.test(HTML) && /id="productDetail93"/.test(HTML) && /결제·환불의 당사자는 똑똑쌤/.test(HTML));
  ok('V93-08 예약 상시 고지(제공 기간·취소·환불)', /id="bookInfo93"/.test(HTML) &&
    /id="bookInfoTerm93"/.test(HTML) && /id="bookInfoRefund93"/.test(HTML));
  ok('V93-09 홈 하단 사업자 푸터', /id="homeBiz93"/.test(HTML) && /225-05-54959/.test(HTML) && /제 2026-경기파주-4962 호/.test(HTML));
  /* v97 · 대표님이 정한 브랜드 문구("불필요한 중개 거품")는 허용한다 —
     금지하는 것은 스스로를 중개 플랫폼·중개 서비스로 소개하거나 직거래를 권하는 표현. */
  ok('V93-10 C2C·수수료 배분 표현 없음(공개 문구)',
    !/중개\s*플랫폼/.test(HTML) && !/중개\s*서비스/.test(HTML) && !/직거래\(수수료 우회\)/.test(HTML) &&
    /불필요한 중개 거품/.test(HTML));
  ok('V93-11 약관 서비스 = 직접 판매·제공', /1:1 방문 운동 60분 프로그램을 직접 판매·제공하는 사업자입니다/.test(HTML));
  ok('V93-12 달력 CSS', /\.cal93-day/.test(CSS) && /\.cal93-dots i\.is-book/.test(CSS) && /\.cal93-day\.is-closed/.test(CSS));
  ok('V93-13 결제 화면 고지 CSS', /\.pinfo93\{/.test(CSS) && /\.p94-card\{/.test(CSS));

  /* ── 1) 첫 화면 · 상품 상세 · 비회원 예약 ─────────────────────── */
  const A = await boot();
  const a = helpers(A.window, A.doc);
  const M = A.window.__ttokttokModel;
  ok('V93-14 JS 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  ok('V93-15 게이트 신뢰 한 줄(수케어 없음)', /10-2490501/.test(a.text('#gateTrust92')) &&
    /지식경제부/.test(a.text('#gateTrust92')) && !/수케어/.test(a.text('#gateTrust92')), a.text('#gateTrust92'));
  ok('V93-16 첫 화면에서 상품 페이지로 1탭', !!a.$('#gateProductLink94') && !!a.$('#screen-product') &&
    /1:1 방문 운동 60분 프로그램/.test(a.text('#screen-product')) && /90,000원/.test(a.text('#screen-product')));
  a.click(a.$('#gateProductLink94'));
  await sleep(60);
  ok('V93-16b 상품 페이지가 열린다', a.$('#screen-product').classList.contains('is-active'));
  a.click(a.$('#gateProduct93'));
  ok('V93-17 상품 상세 시트가 열린다', a.$('#productSheet93').classList.contains('is-open'));
  ok('V93-18 상세에 제공 기간·환불·판매자', /서비스 제공 기간/.test(a.text('#productSum93')) &&
    /90일/.test(a.text('#productSum93')) && /24시간 전/.test(a.text('#productDetail93')) &&
    /환불/.test(a.text('#productDetail93')) && /똑똑쌤/.test(a.text('#productSum93')));
  ok('V93-19 상세 이미지 alt', /alt="선생님이 집에서 1:1 방문 운동을 지도하는 모습"/.test(HTML));
  a.click(a.$('#productBuy93'));
  await sleep(120);
  ok('V93-20 상품 구매 → 비회원 예약 1단계', a.$('#screen-booking').classList.contains('is-active') &&
    /^1/.test(a.text('#bookStepCount')) && A.window.localStorage.getItem('ttokttok_signup_v1') === null);
  ok('V93-21 예약 화면에 제공 기간·환불 상시', /서비스 제공 기간/.test(a.text('#bookInfo93')) &&
    /24시간 전 100% 환불/.test(a.text('#bookInfo93')));

  /* ── 2) 상품 고지가 고른 상품을 따른다 ────────────────────────── */
  const B = await boot({ search: '?auth=demo&intro=0&skipTutorial=1' });
  const b = helpers(B.window, B.doc);
  b.click(b.$('[data-book="p1"]'));
  await sleep(150);
  ok('V93-22 회차권을 고르면 고지도 그 상품(live 1회권: 90,000원·90일, v157 통일)', /1:1 방문 운동 60분 프로그램/.test(b.text('#bookInfoName93')) &&
    /90,000원/.test(b.text('#bookInfoPrice93')) && /90일/.test(b.text('#bookInfoTerm93')) &&
    /24시간 전/.test(b.text('#bookInfoRefund93')), b.text('#bookInfo93'));

  /* ── 3) 선생님 달력 ───────────────────────────────────────────── */
  const rule = { teacherId: 'park', rules: [{ id: 'sch93', weekdays: ['일', '월', '화', '수', '목', '금', '토'], blocks: [{ start: '09:00', end: '12:00' }], slotMin: 60, maxPerDay: 3, exceptions: [], enabled: true }] };
  const C = await boot({ seed: { ttokttok_teacher_schedules_v1: JSON.stringify({ park: rule }) } });
  const c = helpers(C.window, C.doc);
  c.click(c.$('#gateRoles [data-login="therapist"]'));
  await sleep(220);
  c.click(c.$('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-schedule"]'));
  await sleep(120);
  const rows = c.$$('#tpCalGrid .cal93-row');
  ok('V93-23 달력 7열·5~6행', rows.length >= 5 && rows.length <= 6 && c.$$('#tpCalGrid .cal93-row:first-child > *').length === 7, rows.length);
  ok('V93-24 이번 달 칸 수 = 말일', (function () {
    const now = new Date();
    return c.$$('#tpCalGrid .cal93-day[data-cal-day]').length === new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate();
  })());
  ok('V93-25 오늘 칸 표시 + aria-label', (function () {
    const cell = c.$('#tpCalGrid [data-cal-day="' + todayIso() + '"]');
    return !!cell && /is-today/.test(cell.className) && /오늘/.test(cell.getAttribute('aria-label') || '');
  })());
  ok('V93-26 예약 점·대기 점이 있다', c.$$('#tpCalGrid .cal93-dots i.is-book').length >= 1 &&
    c.$$('#tpCalGrid .cal93-dots i.is-wait').length >= 1);
  ok('V93-27 점 범례', /예약/.test(c.text('#tpCalSec93 .cal93-legend')) && /휴무/.test(c.text('#tpCalSec93 .cal93-legend')));
  const waitDay = c.$$('#tpCalGrid .cal93-day').filter((el) => el.querySelector('.cal93-dots i.is-wait'))[0];
  ok('V93-28 대기 요청 날짜를 누르면 그날 요청 카드', (function () {
    if (!waitDay) return false;
    c.click(waitDay);
    return c.$$('#tpReqListFull .req').length >= 1 && c.$$('#tpReqListFull [data-tp-accept]').length >= 1;
  })());
  await sleep(60);
  ok('V93-29 날짜를 누르면 그날 상세 제목', (function () {
    const iso = waitDay.getAttribute('data-cal-day');
    const short = iso.slice(5, 7) + '.' + iso.slice(8, 10);
    return c.text('#tpCalDayTitle').indexOf(short) !== -1 && /\d{1,2}\.\d{2} \([월화수목금토일]\)/.test(c.text('#tpCalDayTitle'));
  })());
  const visitDays = c.$$('#tpCalGrid .cal93-day').filter((el) => el.querySelector('.cal93-dots i.is-book'));
  ok('V93-30 예약 날짜 → 확정 방문 카드', (function () {
    c.click(visitDays[0]);
    return c.$$('#tpScheduleList .tp-sched').length >= 1;
  })());
  ok('V93-31 방문 처리 버튼이 상세 안에', !!c.$('#tpScheduleList .btn') &&
    !!c.$('#tpScheduleList [data-tp-visit-start], #tpScheduleList [data-tp-checkin], #tpScheduleList [data-tp-visit-end]'));
  /* 마감: 그날 통소 휴무 */
  const closeDay = visitDays[0].getAttribute('data-cal-day');
  c.click(c.$('[data-cal-close-toggle]'));
  await sleep(80);
  let sched = JSON.parse(C.window.localStorage.getItem('ttokttok_teacher_schedules_v1') || '{}');
  ok('V93-32 달력에서 휴무 마감 → 저장·점·칩', (sched.park.closedDates || []).indexOf(closeDay) !== -1 &&
    /is-closed/.test(c.$('#tpCalGrid [data-cal-day="' + closeDay + '"]').className) &&
    /휴무/.test(c.text('#tpCalCasts')));
  ok('V93-33 마감 이력', (sched.park.history || []).some((h) => h.action === '휴무 마감'));
  ok('V93-34 마감하면 고객 슬롯에서 닫힌다(모델)', (function () {
    const sl = M.scheduleSlots({ teacherId: 'park', rules: rule.rules, closedDates: [closeDay] }, closeDay, [], 'park');
    return sl.closed === true && sl.reason === 'blocked';
  })());
  c.click(c.$('[data-cal-close-toggle]'));
  await sleep(80);
  sched = JSON.parse(C.window.localStorage.getItem('ttokttok_teacher_schedules_v1') || '{}');
  ok('V93-35 마감 해제 → 저장에서 빠짐', (sched.park.closedDates || []).indexOf(closeDay) === -1 &&
    !/is-closed/.test(c.$('#tpCalGrid [data-cal-day="' + closeDay + '"]').className));
  /* 시간대 마감 */
  ok('V93-36 정기 스케줄이 있으면 시간대 마감 칩', c.$$('[data-cal-slot]').length >= 3, c.$$('[data-cal-slot]').length);
  const slotBtn = c.$('[data-cal-slot="09:00"]');
  c.click(slotBtn);
  await sleep(80);
  sched = JSON.parse(C.window.localStorage.getItem('ttokttok_teacher_schedules_v1') || '{}');
  ok('V93-37 시간대 마감 저장', ((sched.park.blockedSlots || {})[closeDay] || []).indexOf('09:00') !== -1);
  ok('V93-38 시간대 마감이 고객 슬롯에 반영(모델)', (function () {
    const sl = M.scheduleSlots({ teacherId: 'park', rules: rule.rules, blockedSlots: { [closeDay]: ['09:00'] } }, closeDay, [], 'park');
    return sl.times.some((x) => x.time === '09:00' && x.status === 'blocked');
  })());
  c.click(c.$('[data-cal-slot="09:00"]'));
  await sleep(80);
  sched = JSON.parse(C.window.localStorage.getItem('ttokttok_teacher_schedules_v1') || '{}');
  ok('V93-39 시간대 마감 해제', ((sched.park.blockedSlots || {})[closeDay] || []).indexOf('09:00') === -1);
  /* 달 이동 */
  const title0 = c.text('#tpCalTitle');
  c.click(c.$('[data-cal-nav="1"]'));
  await sleep(60);
  ok('V93-40 다음 달 이동', c.text('#tpCalTitle') !== title0 && /년/.test(c.text('#tpCalTitle')));
  c.click(c.$('[data-cal-today]'));
  await sleep(60);
  ok('V93-41 오늘로 돌아오기', c.text('#tpCalTitle') === title0 &&
    !!c.$('#tpCalGrid [data-cal-day="' + todayIso() + '"].is-sel'));
  /* 키보드 */
  ok('V93-42 달력 Enter로 날짜 선택', (function () {
    const target = c.$('#tpCalGrid [data-cal-day="' + addDays(todayIso(), 1) + '"]');
    target.focus();
    target.dispatchEvent(new C.window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
    return !!c.$('#tpCalGrid [data-cal-day="' + addDays(todayIso(), 1) + '"].is-sel');
  })());

  /* ── 4) 고객 홈 · 이용안내 ─────────────────────────────────────── */
  const D = await boot({ search: '?auth=demo&intro=0&skipTutorial=1' });
  const d = helpers(D.window, D.doc);
  d.click(d.$('#gateRoles [data-login="customer"]'));
  await sleep(160);
  ok('V93-43 홈 하단 사업자 푸터 보인다', !!d.$('#homeBiz93') && /225-05-54959/.test(d.text('#homeBiz93')) &&
    /제 2026-경기파주-4962 호/.test(d.text('#homeBiz93')));
  ok('V93-44 홈에 수케어 없음', d.text('#screen-home').indexOf('수케어') === -1);
  d.click(d.$('#homeFirstVisitGuide'));
  await sleep(80);
  const guide = d.text('#guideOwner92');
  ok('V93-45 이용안내 허용 문구 2개만', /10-2490501/.test(guide) && /지식경제부/.test(guide) && guide.indexOf('수케어') === -1, guide.slice(0, 100));
  ok('V93-46 홈 비교표 아래 한 줄', /10-2490501/.test(d.text('#h84Owner92')) && d.text('#h84Owner92').indexOf('수케어') === -1);

  /* ── 5) 불변 ─────────────────────────────────────────────────── */
  ok('V93-47 단가·수수료·시드·사업자 그대로', /90000/.test(HTML) && /70000/.test(HTML) && /22\.2%/.test(HTML) &&
    /TT-261021-7302/.test(HTML) && /225-05-54959/.test(HTML));
  ok('V93-48 시트 목록에 상품 상세 포함', M && Array.isArray(M.a11y.dialogOrder) && M.a11y.dialogOrder.indexOf('#productSheet93') !== -1);

  console.log('\n=== v93 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
})().catch((e) => { console.error(e); process.exitCode = 1; });

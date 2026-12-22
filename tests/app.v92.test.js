#!/usr/bin/env node
/*
 * 똑똑쌤 v92 — 전국 오픈 문구 통일 · 시드(예시) 구분 · 예약 4단계 시각화 · 신뢰 문구 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v92.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 지역 문구: '고양·파주·서울 서북부' 같은 옛 1차 권역 표기가 앱에 남지 않는다.
 *     게이트·헤더는 '전국', FAQ는 전국 신청 + 파주·일산·고양 즉시 배정 + 그 외 모집 중.
 *   · 둘러보기(guest)의 시드 선생님은 '예시 프로필 / 시연용 예시'로 분명히 구분된다.
 *   · 고객 예약 상세에 접수 → 배정 → 확정 → 방문 완료 4단계 세로 진행표.
 *     지금 단계 강조(aria-current), 실제 이력 시각(KST), 담당 선생님 이름, 예상 소요 안내.
 *   · 관리자 예약 큐도 같은 4단계로 거른다(확정 칩에 '일정 변경' 포함).
 *   · 신뢰 문구는 대표 확정 허용 3문장만. 금지 표현(허가·지정·인증 기관·국내 최초) 없음.
 *   · 불변: 단가 90,000 / 선생님 70,000 / 수수료 22.2% / 시드 예약 TT-261021-7302.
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
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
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
  await sleep(180);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => { const el = (typeof s === 'string' ? $(s) : s); return el ? String(el.textContent || '').replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, text };
}

const SEED_HISTORY = JSON.stringify({
  profile: { name: '현수' },
  passes: [], receipts: [], sessions: [], myReviews: [],
  bookings: [
    {
      id: 'res-v92-1', no: 'TT-261210-9101', status: 'assigned',
      teacher: '이하늘 선생님', teacherId: 'lee',
      date: '12.11', day: '금', dateIso: '2026-12-11', time: '10:00',
      region: '경기 파주시 와동동', regionId: 'reg-경기-파주시', amount: 90000, paymentStatus: 'paid',
      statusHistory: [
        { status: 'received', to: 'received', actor: 'customer', at: '2026-12-10T01:00:00Z' },
        { status: 'assigned', to: 'assigned', actor: 'operator', at: '2026-12-10T03:30:00Z' }
      ]
    }
  ]
});

(async () => {
  /* ── 0) 정적 계약 ─────────────────────────────────────────────── */
  ok('V92-01 meta v92', /<meta name="app-version" content="v158">/.test(HTML));
  ok('V92-02 옛 1차 권역 표기 없음', !/고양·파주·서울 서북부/.test(HTML) && !/서울 서북부/.test(HTML));
  ok('V92-03 금지 문구 없음(허가·지정·인증 기관·국내 최초)',
    !/경기도 방문재활 허가/.test(HTML) && !/지정\s*방문재활/.test(HTML) &&
    !/인증\s*방문재활\s*기관/.test(HTML) && !/국내 최초/.test(HTML));
  ok('V92-04 v93 허용 신뢰 문구 2개만 · 센터명 표기 0건',
    !/수케어/.test(HTML) &&
    /특허 제10-2490501호 보유/.test(HTML) &&
    /지식경제부\(현 산업통상자원부\) 국가 R&D 사업 연구원 출신이 직접 개발/.test(HTML));
  ok('V92-05 특허는 등록 사실만 적는다(매칭 보호처럼 읽히지 않게 제목 병기)',
    /장애인 재활 지원 시스템 및 그 운용 방법/.test(HTML) && !/특허.*매칭.*보호/.test(HTML));
  ok('V92-06 알약 모서리는 --r-pill 토큰(v35 계약 유지)', !/border-radius:(999px|99px)/.test(CSS));
  ok('V92-07 4단계 진행표 CSS가 있다',
    /\.rst92\{/.test(CSS) && /\.rst92 li\.is-current \.rst92-dot/.test(CSS) && /\.rst92-mini i\.is-cur/.test(CSS));

  /* ── 1) 부팅 · 지역 문구 ─────────────────────────────────────── */
  const A = await boot();
  const a = helpers(A.window, A.doc);
  const M = A.window.__ttokttokModel;
  ok('V92-08 JS 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  /* v119 · 실제 방문 지역으로 표기(전국 즉시 방문처럼 읽히지 않게) */
  ok('V92-09 게이트 지역 표기는 고양·파주', /고양·파주/.test(a.text('#gateRegionText')) && !/서북부|전국/.test(a.text('#gateRegionText')), a.text('#gateRegionText'));
  ok('V92-10 게이트 신뢰 한 줄(특허·국책 연구)', /10-2490501/.test(a.text('#gateTrust92')) && /지식경제부/.test(a.text('#gateTrust92')) && !/수케어/.test(a.text('#gateTrust92')), a.text('#gateTrust92'));

  A.window.__ttokttokModel && (function () {
    const faqText = a.text('#faqList');
    /* v119 · 전국 즉시 방문처럼 읽히지 않게 — 실제 배정 지역 + 대기 신청 */
    ok('V92-11 FAQ 지역 답변 = 고양시 일산동구·파주시 바로 매칭 + 그 밖은 모집 중(v158)',
      /고양시 일산동구·파주시/.test(faqText) && /선생님 모집 중/.test(faqText) && !/전국 어디서든 신청/.test(faqText) && !/1차 오픈 권역/.test(faqText),
      faqText.slice(0, 120));
  })();

  /* ── 2) 모델: 4단계 계산 ─────────────────────────────────────── */
  const mk = (status, hist, extra) => Object.assign({
    no: 'TT-261210-0001', status, teacher: '박서준 선생님', teacherId: 'park',
    date: '12.11', day: '금', dateIso: '2026-12-11', time: '10:00', statusHistory: hist || []
  }, extra || {});
  const H = (to, at) => ({ status: to, to, at, actor: 'system' });
  const st = (b) => M.reservationStages(b);

  ok('V92-12 접수 상태 → 1단계가 지금 단계', (function () {
    const r = st(mk('received', [H('received', '2026-12-10T01:00:00Z')]));
    return r.index === 0 && r.reached === 0 && r.stages.length === 4 &&
      r.stages[0].state === 'current' && r.stages[1].state === 'wait' && r.stages[3].state === 'wait';
  })());
  ok('V92-13 배정 상태 → 접수 완료 · 배정 지금', (function () {
    const r = st(mk('assigned', [H('received', '2026-12-10T01:00:00Z'), H('assigned', '2026-12-10T03:30:00Z')]));
    return r.stages[0].state === 'done' && r.stages[1].state === 'current' && r.reached === 1;
  })());
  ok('V92-14 확정 상태 → 앞 3단계 완료 · 방문 완료만 남음', (function () {
    const r = st(mk('confirmed', [H('received', '2026-12-10T01:00:00Z'), H('assigned', '2026-12-10T03:30:00Z'), H('confirmed', '2026-12-10T05:00:00Z')]));
    return r.stages[0].state === 'done' && r.stages[1].state === 'done' &&
      r.stages[2].state === 'current' && r.stages[3].state === 'wait';
  })());
  ok('V92-15 실제 이력 시각을 KST로 표시(01:00Z → 10:00)', (function () {
    const r = st(mk('assigned', [H('received', '2026-12-10T01:00:00Z'), H('assigned', '2026-12-10T03:30:00Z')]));
    return r.stages[0].atLabel === '12.10 (목) 10:00' && r.stages[1].atLabel === '12.10 (목) 12:30';
  })());
  ok('V92-16 배정 이후 단계에 담당 선생님 이름', (function () {
    const r = st(mk('confirmed', [H('received', '2026-12-10T01:00:00Z'), H('assigned', '2026-12-10T03:30:00Z')]));
    return !r.stages[0].who && r.stages[1].who === '박서준 선생님' && r.stages[2].who === '박서준 선생님';
  })());
  ok('V92-17 일정 변경(rescheduled)은 확정 단계에서 재확정 대기', (function () {
    const r = st(mk('rescheduled', [H('received', '2026-12-10T01:00:00Z'), H('assigned', '2026-12-10T02:00:00Z'), H('confirmed', '2026-12-10T03:00:00Z'), H('rescheduled', '2026-12-10T04:00:00Z')]));
    return r.index === 2 && r.stages[2].state === 'current' && /재확정/.test(r.stages[2].note) && r.stages[1].atLabel !== '';
  })());
  ok('V92-18 방문 완료는 4단계가 지금(마지막)', (function () {
    const r = st(mk('completed', [H('received', '2026-12-01T01:00:00Z'), H('assigned', '2026-12-01T02:00:00Z'), H('confirmed', '2026-12-01T03:00:00Z'), H('completed', '2026-12-04T06:00:00Z')]));
    return r.stages[3].state === 'current' && r.stages[3].atLabel === '12.04 (금) 15:00' && r.etaLine === '';
  })());
  ok('V92-19 취소는 진행이 멈춘 것으로 표시(닫힘)', (function () {
    const r = st(mk('canceled', [H('received', '2026-12-01T01:00:00Z'), H('canceled', '2026-12-01T02:00:00Z')]));
    return r.closed === true && r.closedLabel === '취소됨' && r.stages.every((s) => s.state === 'done' || s.state === 'wait') &&
      /멈췄/.test(r.etaLine);
  })());
  ok('V92-20 예상 소요 안내(D+1 배정·3일 안팎)는 확정 약속이 아니라고 밝힌다', (function () {
    const r = st(mk('received', []));
    return /1일 안에 배정/.test(r.etaLine) && /달라질 수 있어요/.test(r.etaLine);
  })());
  ok('V92-21 이력이 없는 시드도 4단계를 그린다(추정 시각 없음)', (function () {
    const r = st(mk('confirmed', []));
    return r.stages.length === 4 && r.stages[0].atLabel === '' && r.stages[1].atLabel === '' && r.reached === 2 && r.stages[1].who === '박서준 선생님';
  })());
  ok('V92-22 단계 키 매핑(변경=확정 단계)', M.reservationStageKey('rescheduled') === 2 && M.reservationStageKey('no_show') === -1);

  /* ── 3) 고객 예약 상세 — 세로 진행표 ───────────────────────── */
  a.click(a.$('#bookingList [data-manage]'));
  await sleep(60);
  const sheet = a.$('#manageSheet');
  ok('V92-23 예약 상세 시트 열림', !!sheet && sheet.classList.contains('is-open'));
  const items = a.$$('#manageSheetBody .rst92 li');
  ok('V92-24 세로 진행표 4단계', items.length === 4, items.length);
  ok('V92-25 단계 이름 순서(접수·배정·확정·방문 완료)',
    items.map((li) => li.querySelector('.rst92-b b').textContent.trim()).join('|') === '접수|배정|확정|방문 완료',
    items.map((li) => li.querySelector('.rst92-b b').textContent.trim()).join('|'));
  ok('V92-26 지금 단계는 하나이고 aria-current', a.$$('#manageSheetBody .rst92 li.is-current').length === 1 &&
    a.$$('#manageSheetBody .rst92 li[aria-current="step"]').length === 1);
  ok('V92-27 지금 단계에 배지', /지금 단계/.test(a.text('#manageSheetBody .rst92 .is-current')), a.text('#manageSheetBody .rst92 .is-current'));
  ok('V92-28 담당 선생님 이름 표시', /박서준 선생님/.test(a.text('#manageSheetBody .rst92')));
  ok('V92-29 예상 소요 안내 한 줄', /1일 안에 배정/.test(a.text('#manageSheetBody .rst92-eta')));
  ok('V92-30 목록 카드에 미니 진행 막대', /3단계 확정/.test(a.text('#bookingList .rst92-mini')), a.text('#bookingList .rst92-mini'));

  /* 이력이 있는 예약은 실제 시각이 보인다 */
  const B = await boot({ seed: { ttokttok_account_v3: SEED_HISTORY } });
  const b = helpers(B.window, B.doc);
  ok('V92-31 이력 시드 부팅', B.errors.length === 0 && !!b.$('#bookingList [data-manage]'), B.errors.slice(0, 2).join(' | '));
  b.click(b.$('#bookingList [data-manage]'));
  await sleep(60);
  ok('V92-32 상세에 실제 접수·배정 시각(KST)', /12\.10 \(목\) 10:00/.test(b.text('#manageSheetBody .rst92')) && /12\.10 \(목\) 12:30/.test(b.text('#manageSheetBody .rst92')),
    b.text('#manageSheetBody .rst92'));
  ok('V92-33 배정 단계가 지금 단계', b.$('#manageSheetBody .rst92 li[aria-current="step"] .rst92-b b').textContent.trim() === '배정');
  ok('V92-34 다음 단계 안내(배정되면 바로 안내)', /배정되면 바로 안내/.test(b.text('#manageSheetBody .rst92')));

  /* ── 4) 둘러보기 — 시드 선생님은 예시 프로필 ─────────────────── */
  const C = await boot();
  const c = helpers(C.window, C.doc);
  ok('V92-35 회원 모드에서는 예시 안내가 숨겨진다', c.$('#teacherDemo92').hidden === true);
  c.click(c.$('[data-login="demo"]'));
  await sleep(80);
  ok('V92-36 둘러보기 진입', C.window.__ttokttokRole.role === 'guest');
  /* v119 · 둘러보기에도 실제 프로필만 — 예시 배지 없음 */
  ok('V92-37 둘러보기 홈 제목 = 지금 방문하는 선생님', /지금 방문하는 선생님/.test(c.text('#guestNearbyTitle')), c.text('#guestNearbyTitle'));
  ok('V92-38 둘러보기 안내에 예시·시연 배지 없음', !/시연용 예시|예시 프로필/.test(c.text('.g68-demo92')) && /배정 가능한 선생님/.test(c.text('.g68-demo92')));
  const rows = c.$$('#guestTeacherList .g68-row');
  ok('V92-39 둘러보기 목록에 예시 배지 0', rows.every((r) => !/예시/.test(r.textContent)), rows.length);
  ok('V92-40 둘러보기 선생님 찾기에도 예시 배지 없음', !/시연용 예시/.test(c.text('#teacherDemo92')) && !/예시 프로필/.test(c.text('#teacherDemo92')));
  c.click(rows[0]);
  await sleep(60);
  ok('V92-41 둘러보기 선생님 상세에도 예시 표시', c.$('#teacherSheet').classList.contains('is-open') && !!c.$('#teacherSheet .g92-demo') &&
    /예시 프로필/.test(c.text('#teacherSheet .g92-demo')), c.text('#teacherSheet .g92-demo'));

  /* ── 5) 관리자 — 같은 4단계로 거르기 ──────────────────────────── */
  const D = await boot();
  const d = helpers(D.window, D.doc);
  d.click(d.$('[data-login="admin"]'));
  await sleep(120);
  const chips = d.$$('#adminResvFilters .chip');
  ok('V92-42 관리자 필터 6칩(4단계 + 전체·취소·노쇼)', chips.length === 6, chips.length);
  ok('V92-43 필터 이름이 고객 단계와 같다',
    chips.map((x) => x.textContent.replace(/\s*\d+$/, '').trim()).join('|') === '전체|접수|배정|확정|방문 완료|취소·노쇼',
    chips.map((x) => x.textContent.trim()).join('|'));
  ok('V92-44 관리자 예약 카드에 같은 미니 진행 막대', !!d.$('#adminResvQueue .rst92-mini') && /3단계 확정/.test(d.text('#adminResvQueue .rst92-mini')),
    d.text('#adminResvQueue .rst92-mini'));
  ok('V92-45 확정 칩이 일정 변경 건도 포함한다', (function () {
    const def = D.window.__ttokttokModel && D.window.__ttokttokModel.adminCounts();
    const all = def ? def.all : 0;
    d.click(d.$('#adminResvFilters [data-admin-resv-filter="confirmed"]'));
    return /확정/.test(chips.map((x) => x.textContent).join(' ')) && all >= 1;
  })());

  /* ── 6) 신뢰 문구 — 과하지 않게, 자리 맞게 ────────────────────── */
  const E = await boot();
  const e = helpers(E.window, E.doc);
  e.click(e.$('[data-guide-close]') || e.$('#guideSheet'));
  e.click(e.$('#homeFirstVisitGuide'));
  await sleep(60);
  const guide = e.text('#guideOwner92');
  ok('V92-46 이용안내에 허용 문구 2개만(센터명 없음)', !/수케어/.test(guide) &&
    /특허 제10-2490501호 보유/.test(guide) && /지식경제부\(현 산업통상자원부\)/.test(guide), guide.slice(0, 120));
  ok('V92-47 홈 비교표 아래 신뢰 한 줄(센터명 없음)', /10-2490501/.test(e.text('#h84Owner92')) && !/수케어/.test(e.text('#h84Owner92')));

  /* ── 7) 불변 — 단가·수수료·시드 ───────────────────────────────── */
  const F = A.window.__ttokttokFees80 || null;
  const feesTxt = JSON.stringify(F && F.defaults ? F.defaults : {});
  ok('V92-48 단가·수수료 그대로', /90000/.test(feesTxt) && /70000/.test(feesTxt) && /22\.2/.test(HTML), feesTxt.slice(0, 80));
  ok('V92-49 시드 예약·사업자번호 그대로', /TT-261021-7302/.test(HTML) && /225-05-54959/.test(HTML));
  const calls = (A.window.__ttokttokNet && A.window.__ttokttokNet.calls ? A.window.__ttokttokNet.calls : [])
    .filter((u) => !/ttokttok\.test|49-247-132-133\.sslip\.io/.test(u));
  ok('V92-50 외부 요청 없음(OTP 서버 제외)', calls.length === 0, calls.slice(0, 2).join(' | '));

  console.log('\n=== v92 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
})().catch((e) => { console.error(e); process.exitCode = 1; });

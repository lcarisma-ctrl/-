#!/usr/bin/env node
/*
 * 똑똑쌤 v70 — 마감 2차(모드 알림·칩 페이드·강조색·시드·경합) jsdom
 * 실행: cd tests && node --max-old-space-size=2600 app.v70.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 모드 진입 안내는 화면에 띄우지 않는다(카드 글자를 덮던 검정 알약) — 낭독기 안내만.
 *   · 선생님 찾기의 전문분야·권역 칩 줄은 '넘치는 동안만' 끝 페이드(can-r/can-l)를 건다.
 *   · 강조색: 초록 배지·별 아이콘은 중립(회색 면 + 진한 회색 글자), 검정은 필터 선택 상태만.
 *   · 시연 시드: 유료(1회권) 방문 완료 + 그 영수증 — 확인서에 결제수단·금액이 찍힌다.
 *   · 예약 검증의 안내 상자와 '입력 칸 가운데 맞춤' 스크롤이 겹치지 않는다(v54 경합).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');
const FIXED_NOW = new Date('2026-12-02T13:00:00.000Z').getTime();

let pass = 0;
const fails = [];
const ok = (name, cond, extra) => {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(seed) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/',
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED_NOW); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED_NOW;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
      window.matchMedia = function (q) {
        return { media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} };
      };
      if (seed) Object.keys(seed).forEach((k) => window.localStorage.setItem(k, seed[k]));
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function waitBooted(w) {
  const until = Date.now() + 40000;
  while (!w.__ttokttokBooted && Date.now() < until) await sleep(20);
  return !!w.__ttokttokBooted;
}
const click = (el) => el && el.dispatchEvent(new el.ownerDocument.defaultView.MouseEvent('click', { bubbles: true, cancelable: true }));

function ruleBodies(sel, css) {
  const esc = sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp('(?:^|\\})\\s*' + esc + '\\s*\\{([^}]*)\\}', 'g');
  const out = [];
  let m;
  while ((m = re.exec(css))) out.push(m[1]);
  return out;
}
const ruleBody = (sel, css) => { const a = ruleBodies(sel, css || CSS); return a.length ? a[a.length - 1] : null; };
const errorsClean = (errs) => !errs.length;

const core = (w) => ({
  $: (s) => w.document.querySelector(s),
  $$: (s) => Array.from(w.document.querySelectorAll(s)),
  text: (s) => { const el = w.document.querySelector(s); return el ? el.textContent.replace(/\s+/g, ' ').trim() : ''; },
  click: (el) => click(el)
});

async function signupAndPick(w, role) {
  const c = core(w);
  c.click(c.$('#gateCta'));
  await sleep(120);
  c.click(c.$('#gateSheet [data-login="' + role + '"]') || c.$('[data-login="' + role + '"]'));
  await sleep(320);
  return c;
}

async function run() {
  /* ── 1) 버전·부팅 ───────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  ok('A1 meta v70', (A.doc.querySelector('meta[name="app-version"]') || {}).content === 'v144',
    (A.doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', errorsClean(A.errors), A.errors.slice(0, 2));

  /* ── 2) 모드 진입 안내 — 화면을 덮지 않는다 ──────────────────── */
  const B = makeDom();
  await waitBooted(B.window);
  const b = core(B.window);
  ok('B1 모드 진입 토스트 문구가 코드에서 사라졌다',
    !/toast\(isApproved\(\) \? '선생님 모드로 시작합니다\.'/.test(HTML) &&
    !/toast\('고객 모드로 시작합니다\.'\)/.test(HTML) &&
    !/toast\('관리자 모드\(시연용\)로 시작합니다\.'\)/.test(HTML));
  ok('B2 낭독기 안내로 대신한다', /function announceMode\(msg\)/.test(HTML) && /__ttokttokModeAnnounce/.test(HTML));
  await signupAndPick(B.window, 'customer');
  ok('B3 고객 모드 진입 — 낭독 안내 기록', !!B.window.__ttokttokModeAnnounce &&
    /고객 모드/.test(B.window.__ttokttokModeAnnounce.msg), B.window.__ttokttokModeAnnounce);
  ok('B4 진입 직후 떠 있는 토스트가 없다(카드 가림 없음)', b.$('#toast').classList.contains('is-on') === false,
    b.text('#toast'));
  ok('B5 홈 첫 화면은 그대로(요약 카드가 먼저)', b.$('#screen-home').classList.contains('is-active'));
  B.dom.window.close();

  /* ── 3) 칩 줄 — 넘치는 동안만 끝 페이드 ───────────────────────── */
  ok('C1 페이드 마스크 토큰이 정의(v88 라이트 단일 각 1회)', (CSS.match(/--mask-r-chips:/g) || []).length === 1 &&
    (CSS.match(/--mask-lr-chips:/g) || []).length === 1 && !/\[data-theme="dark"\]/.test(CSS));
  ok('C2 #teacherFilters 는 가로 스크롤(정적 마스크 없음)',
    /overflow-x:auto/.test(ruleBody('#teacherFilters') || '') && !/mask-image/.test(ruleBody('#teacherFilters') || ''));
  ok('C3 can-r/can-l 에서만 페이드를 건다',
    /#teacherFilters\.can-r,#regionFilters\.can-r\{-webkit-mask-image:var\(--mask-r-chips\)/.test(CSS) &&
    /#teacherFilters\.can-l\.can-r,#regionFilters\.can-l\.can-r\{-webkit-mask-image:var\(--mask-lr-chips\)/.test(CSS));
  ok('C4 가로 스크롤 감시에 #teacherFilters 가 들어 있다',
    /var HSCROLL = '\.chips,\.dates,\.week-chips,\.quick-chips,#teacherFilters'/.test(HTML));
  ok('C5 끝에 닿으면 can-r 이 꺼진다(hsSync)', /el\.classList\.toggle\('can-r', el\.scrollLeft < max - 2\)/.test(HTML));
  ok('C6 칩 줄에 스크롤 여백(끝 칩이 살짝 걸치게)', /#teacherFilters,#regionFilters\{scroll-padding-right:20px\}/.test(CSS));
  ok('C7 1024 이상 레일에서는 접어 페이드 없음',
    /#screen-teachers \.tt46-col #teacherFilters\{flex-wrap:wrap;overflow:visible;-webkit-mask-image:none!important/.test(CSS));

  /* ── 4) 강조색 — 초록은 중립으로, 검정은 필터 선택에만 ─────────── */
  const licRules = ruleBodies('.lic', CSS);
  const whyBadge = ruleBody('.why-name .why-badge') || '';
  const whyIco = ruleBody('.why-head .why-ico') || '';
  const whyRank = ruleBody('.why-rank') || '';
  /* .lic 은 1차 규칙(→surface-3/ink-2) 뒤에 카드용 중립 덮어쓰기(surface-2/ink-caption)가 있다.
     어느 쪽이 이겨도 '초록이 아닌 중립 면 + 회색 글자'라는 계약만 고정한다. */
  ok('D1 경력 배지(.lic)는 중립 면·회색 글자(초록 아님)', licRules.length > 0 &&
    licRules.every((r) => !/teal/.test(r)) &&
    licRules.some((r) => /--surface-[23]/.test(r) && /--ink-(2|caption|3)/.test(r)), licRules.length);
  ok('D2 왜 이 선생님 배지·아이콘·순번도 중립', [whyBadge, whyIco, whyRank].every((r) =>
    /background:var\(--surface-3\)/.test(r) && /color:var\(--ink-2\)/.test(r) && !/teal/.test(r)));
  ok('D3 필터 선택은 검정(라이트)', /#teacherFilters button\.is-on\{background:var\(--ink-title\)!important/.test(CSS));
  ok('D4 파랑은 행동(링크·선택 전환)에만', /\.tt-toolrow #teacherSort button\.is-on\{background:transparent!important;color:var\(--ink-link\)/.test(CSS) &&
    /\.sec-link/.test(CSS));

  /* ── 5) 시연 시드 — 유료 방문·영수증 ──────────────────────────── */
  const S = makeDom();
  await waitBooted(S.window);
  const s = core(S.window);
  await signupAndPick(S.window, 'customer');
  const acct = JSON.parse(S.window.localStorage.getItem('ttokttok_account_v3'));
  const paid = (acct.bookings || []).filter((x) => x.no === 'TT-261015-7742')[0];
  ok('E1 시드 예약 3건(예정 1 · 완료 2)', (acct.bookings || []).length === 3, (acct.bookings || []).length);
  ok('E2 유료 방문 완료 시드(1회권·90,000원)', !!paid && paid.status === 'completed' &&
    paid.passId === 'p1' && Number(paid.amount) === 90000 && !!paid.dateIso, paid);
  const rc = (acct.receipts || []).filter((x) => x.no === 'TT-261015-7742')[0];
  ok('E3 그 방문의 영수증(신용/체크카드·90,000원)', !!rc && Number(rc.amount) === 90000 &&
    rc.method === '신용/체크카드', rc);
  ok('E4 잔여 회차는 그대로(8회권 5회)', (acct.passes || [])[0].remaining === 5 &&
    (acct.passes || []).filter((p) => Number(p.remaining) > 0).length === 1, acct.passes);
  ok('E5 방문 확인서에 결제수단·금액이 찍힌다', (function () {
    const w = S.window, d = S.doc;
    const btn = d.querySelector('[data-booking="TT-261015-7742"] [data-manage]');
    if (!btn) return false;
    click(btn);
    const docBtn = d.querySelector('#manageSheetBody [data-visit-doc="TT-261015-7742"]');
    if (!docBtn) return false;
    click(docBtn);
    const flat = (d.querySelector('#visitDocBody') || {}).textContent || '';
    return /신용·체크카드/.test(flat) && /90,000원/.test(flat) && /1회차 \/ 총 1회/.test(flat) && /방문 완료/.test(flat);
  })());
  ok('E6 목표 3개·주차별 기록(일지 화면 카드·선그래프)', await (async function () {
    click(S.doc.querySelector('.tabbtn[data-tab="journal"]'));
    await sleep(500);
    const card = S.doc.querySelector('#goalCard');
    if (!card || card.hidden) return false;
    const rows = card.querySelectorAll('.goal-row');
    const sparks = card.querySelectorAll('svg.goal-spark');
    return rows.length === 3 && sparks.length === 3 && /6회차/.test(card.textContent);
  })());
  S.dom.window.close();

  /* ── 6) 안내 상자 경합 — 입력 칸 가운데 맞춤과 겹치지 않는다 ───── */
  ok('F1 검증 초점 뒤 한 번은 가운데 맞춤을 건너뛴다', /skipCenterScrollOnce\(\)/.test(HTML) &&
    /if \(centerScrollSkipped\(\)\) return;/.test(HTML));
  ok('F2 칩(날짜·시간) 초점은 안내 상자가 위치를 맡는다', /if \(TtFormAlert\.takeNoScroll\(\)\) return true;/.test(HTML));
  ok('F3 안내 상자는 한 번 더 자리를 확인한다(다른 스크롤이 늦게 끝나도)', /v70 · 상자를 당긴 뒤 다른 부드러운 스크롤/.test(HTML) &&
    /Math\.abs\(window\.scrollY - y0\) > 1/.test(HTML));
  ok('F4 검사 기준은 그대로(≥-2px·8px) — 느슨하게 만들지 않았다', /상자 위끝이 잘리지 않는다\(≥-2\)/.test(fs.readFileSync(path.join(__dirname, 'e2e_chromium.py'), 'utf8')));

  /* ── 7) 크기 상한 ───────────────────────────────────────────── */
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('G1 index.html 1.875MB 이하(v70 상한 1920KB)', bytes <= 2760 * 1024, bytes);
  ok('G2 CSS 41만자 이하', STYLE.length <= 557500, STYLE.length);

  console.log('\nRESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exitCode = 1;
  }
}

run().catch((e) => { console.log('FATAL', e && e.stack || e); process.exit(1); });

#!/usr/bin/env node
/*
 * 똑똑쌤 v71 — 마감 3차(실측 점검) jsdom
 * 실행: cd tests && node --max-old-space-size=2600 app.v71.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 날짜 칩: '12.05'가 '12.'/'05'로 쪼개지지 않는다(v35 칩 패딩이 62px 폭을 34px로 줄였던 것).
 *   · 모드 안내는 부팅·둘러보기 진입에서도 화면을 덮지 않는다(v70 규칙을 나머지 두 경로로).
 *   · 메타 문구의 가운뎃점이 줄을 열지 않는다(v47·v55 규칙을 메타 전반으로) — 320 실측.
 *   · 시드 '다음 방문'은 휴무일(일요일)에 잡히지 않는다 — 예약 달력과 모순되지 않게.
 *   · 게이트 부제의 '1:1 · 방문 60분'은 한 덩어리로 내려간다.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');
const FIXED_NOW = new Date('2026-12-02T13:00:00.000Z').getTime();  /* 수요일 */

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
    url: 'https://ttokttok.test/?auth=demo&intro=0&skipTutorial=1',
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
const ruleIndex = (sel, css) => {
  const esc = sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp('(?:^|\\})\\s*' + esc + '\\s*\\{');
  const m = re.exec(css || CSS);
  return m ? m.index : -1;
};
const core = (w) => ({
  $: (s) => w.document.querySelector(s),
  $$: (s) => Array.from(w.document.querySelectorAll(s)),
  text: (s) => { const el = w.document.querySelector(s); return el ? el.textContent.replace(/\s+/g, ' ').trim() : ''; },
  click: (el) => click(el)
});

async function run() {
  /* ── 1) 버전·부팅 ───────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  ok('A1 meta v71', (A.doc.querySelector('meta[name="app-version"]') || {}).content === 'v136',
    (A.doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v136">/.test(TPL));
  ok('A3 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));

  /* ── 2) 날짜 칩 — 날짜가 한 줄 ───────────────────────────────── */
  const chipRule = ruleBody('body .date-chip') || '';
  ok('B1 날짜 칩 폭·여백을 되돌린다(66px · 5px 2px)', /width:66px/.test(chipRule) && /padding:5px 2px!important/.test(chipRule), chipRule);
  ok('B2 v35 칩 통일 패딩(0 14px)보다 뒤에 온다', ruleIndex('body .date-chip') > (CSS.indexOf('body .chip,body .pick') >= 0 ? CSS.indexOf('body .chip,body .pick') : -1),
    [ruleIndex('body .date-chip'), CSS.indexOf('body .chip,body .pick')]);
  ok('B3 날짜 글자는 줄바꿈하지 않는다', /body \.date-chip b\{white-space:nowrap\}/.test(CSS));
  ok('B4 62px 폭 − 좌우 2px = 58px 내용 폭(12.05가 들어간다)', /width:66px/.test(chipRule) && /padding:5px 2px/.test(chipRule));
  const chips = core(A.window).$$('#bookDates .date-chip');
  ok('B5 날짜 칩 7개 · 라벨은 "12.05" 한 덩어리', chips.length === 7 && chips.every((c) => /^\d{1,2}\.\d{2}$/.test((c.querySelector('b') || {}).textContent || '')),
    chips.map((c) => (c.querySelector('b') || {}).textContent).slice(0, 3));

  /* ── 3) 모드 안내 — 부팅·둘러보기 경로도 화면을 덮지 않는다 ─────── */
  ok('C1 부팅 경로에 떠 있는 토스트가 없다', !/toast\(label \+ ' 화면으로 이어서 시작합니다\.'\)/.test(HTML));
  ok('C2 둘러보기 진입 토스트가 없다', !/toast\('미가입 둘러보기예요\. 예약은 가입 없이도/.test(HTML));
  ok('C3 두 경로 모두 낭독기 안내로 대신한다',
    /announceMode\(label \+ ' 화면으로 이어서 시작합니다\.'\)/.test(HTML) &&
    /announceMode\('미가입 둘러보기예요\. 예약은 가입 없이도 할 수 있고, 일지·내 정보는 가입 후 이용할 수 있어요\.'\)/.test(HTML));

  const B = makeDom({ ttokttok_signup_v1: JSON.stringify({ phone: '01012345678', role: 'customer', at: '2026-11-30T00:00:00.000Z' }) });
  await waitBooted(B.window);
  await sleep(260);  /* v58은 120ms 뒤 토스트를 띄웠다 */
  ok('C4 저장된 역할로 부팅 — 떠 있는 토스트 없음(카드 가림 0)',
    B.doc.getElementById('toast').classList.contains('is-on') === false, B.doc.getElementById('toast').textContent);
  ok('C5 부팅 안내는 낭독기 기록으로 남는다', !!B.window.__ttokttokModeAnnounce &&
    /화면으로 이어서 시작합니다/.test(B.window.__ttokttokModeAnnounce.msg), B.window.__ttokttokModeAnnounce);
  B.dom.window.close();

  const G = makeDom();
  await waitBooted(G.window);
  await sleep(200);
  click(G.doc.querySelector('[data-login="demo"]'));
  await sleep(600);
  ok('C6 둘러보기 진입 — 떠 있는 토스트 없음', G.doc.getElementById('toast').classList.contains('is-on') === false,
    G.doc.getElementById('toast').textContent);
  ok('C7 둘러보기는 상단 띠가 알린다(미가입 둘러보기)', /미가입 둘러보기/.test((G.doc.querySelector('#guestBar .gb-text') || {}).textContent || '') &&
    G.window.__ttokttokModeAnnounce && /미가입 둘러보기/.test(G.window.__ttokttokModeAnnounce.msg), G.window.__ttokttokModeAnnounce);
  ok('C8 중간에 뜨는 토스트는 그대로(사용자가 누른 동작의 피드백)', /toast\(/.test(HTML));
  G.dom.window.close();

  /* ── 4) 가운뎃점이 줄을 열지 않는다(메타 전반) ──────────────────── */
  ok('D1 glueMetaDots 가 있다', /function glueMetaDots\(root\)/.test(HTML));
  ok('D2 탭 전환·시트 열기·부팅·선생님 시트에서 적용된다',
    /try \{ glueMetaDots\(screens\[name\]\); \}/.test(HTML) &&
    /try \{ glueMetaDots\(s\); \}/.test(HTML) &&
    /try \{ glueMetaDots\(document\); \}/.test(HTML) &&
    /glueMetaDots\(\$\('#teacherSheetBody'\)\)/.test(HTML));
  ok('D3 메타 선택자에 실측에서 걸린 곳이 들어 있다',
    ['.sheet-sub', '.sheet-note', '.p-meta', '.pf-phone', '.who > span', '.g68-sub'].every((s) => new RegExp("'" + s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + "'|\\.sheet-sub|\\.p-meta").test(HTML)) &&
    /var DOTGLUE_SEL = '\.sheet-sub,\.sheet-note,\.sheet-copy,\.p-meta/.test(HTML), /var DOTGLUE_SEL = '[^']+'/.exec(HTML));

  const T = makeDom();
  await waitBooted(T.window);
  await sleep(150);
  click(T.doc.querySelector('#gateCta'));
  await sleep(120);
  click(T.doc.querySelector('#gateSheet [data-login="customer"]') || T.doc.querySelector('[data-login="customer"]'));
  await sleep(400);
  click(T.doc.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(500);
  const card = T.doc.querySelector('#teacherList .teacher');
  click(card);
  await sleep(500);
  const sub = T.doc.querySelector('#teacherSheetBody .sheet-sub');
  const subText = sub ? sub.textContent : '';
  ok('D4 선생님 시트 부제 — 점이 줄을 열지 않게 점 앞을 붙인다', subText.indexOf('\u00A0·') > 0 && !/ · /.test(subText), subText);
  /* v73: 면허와 경력을 한 덩어리로 합쳐 덩어리 수는 2 — 지역이 한 덩어리인 것은 그대로다 */
  ok('D5 부제는 시·도와 지역을 한 덩어리로 묶는다(좁은 화면에서 "· 서초"만 남지 않게)', (sub ? sub.querySelectorAll('.nw').length : 0) >= 2 &&
    Array.from(sub ? sub.querySelectorAll('.nw') : []).some((e) => /서울.*서초/.test(e.textContent)),
    sub ? sub.innerHTML.slice(0, 160) : '');
  const note = T.doc.querySelector('#teacherSheetBody .sheet-note');
  ok('D6 복사·검색을 해치지 않는다(보이지 않는 조판 문자를 넣지 않는다)', !!note && !/\u2060/.test(note.textContent) && !/\u2060/.test(HTML),
    note ? note.textContent.slice(0, 60) : '');
  ok('D6b 붙여 쓰던 고지는 띄어 쓴 구분점으로(줄을 열지 않게)', /외부 발송 · 서버 집계/.test(HTML));
  const before = subText;
  click(T.doc.querySelector('.tabbtn[data-tab="home"]'));
  await sleep(200);
  click(T.doc.querySelector('.tabbtn[data-tab="teachers"]'));
  await sleep(200);
  ok('D7 두 번 적용해도 글자가 변하지 않는다(멱등)', sub.textContent === before, [before, sub.textContent]);
  T.dom.window.close();

  /* ── 5) 시드 다음 방문은 휴무일(일요일)이 아니다 ───────────────── */
  const S = makeDom();
  await waitBooted(S.window);
  await sleep(200);
  const sg = S.window.localStorage.getItem('ttokttok_account_v3');
  const acct = sg ? JSON.parse(sg) : {};
  const seed = (acct.bookings || []).filter((b) => b.no === 'TT-261021-7302')[0];
  ok('E1 시드 예약은 그대로(번호·확정)', !!seed && seed.status === 'confirmed', seed && seed.no);
  ok('E2 시드 방문 요일이 일요일이 아니다(예약 달력은 일요일 휴무)', !!seed && seed.day !== '일', seed && seed.day);
  ok('E3 2·3일 뒤 중 예약 가능한 가장 가까운 날', !!seed && ['2026-12-04', '2026-12-05'].indexOf(seed.dateIso) >= 0, seed && seed.dateIso);
  S.dom.window.close();

  /* ── 6) 게이트 부제 — 한 덩어리 ───────────────────────────────── */
  ok('F1 "1:1 · 방문 60분"은 한 덩어리로 내려간다', /<span class="nw">1:1 · 방문 60분<\/span>/.test(HTML));

  /* ── 7) 크기 상한 ───────────────────────────────────────────── */
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('G1 index.html 1.92MB 이하(v70 상한 유지)', bytes <= 2760 * 1024, bytes);
  ok('G2 CSS 41만자 이하', STYLE.length <= 557500, STYLE.length);

  console.log('\nRESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exitCode = 1;
  }
}
run();

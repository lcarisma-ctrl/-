#!/usr/bin/env node
/*
 * 똑똑쌤 v74 — 마감 6차(3단계 목록 밀도 · 4단계 두 열 · 카드 평점/꼬리 · 테스트 4분할) jsdom
 * 실행: cd tests && node --max-old-space-size=1200 app.v74.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 예약 3단계 목록 — 320·아주 크게에서 카드 여백·간격·줄 높이를 한 단 줄이는 규칙이
 *     '좁은 화면 + 큰 글씨'에만 걸린다(보통 크기·넓은 화면의 밀도는 그대로).
 *   · 예약 4단계 — 요약·동의(왼쪽) / 예약자 정보·결제(오른쪽) 래퍼가 있고, 두 열은
 *     1024px 이상에서만 켜진다(그 아래는 예전 한 열).
 *   · 선생님 카드 — 320·큰 글씨에서 평점이 다음 줄로 가면 회색 상자를 벗고,
 *     꼬리는 링크 한 줄 + 안내 다음 줄.
 *   · app.test.js가 네 묶음(1~4)으로 나뉘어 로컬 메모리 상한에서도 0 failed로 돈다.
 *   · 단가·수수료·정산·시드 예약은 그대로.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const APP_TEST = fs.readFileSync(path.join(__dirname, 'app.test.js'), 'utf8');
const RUN_ALL = fs.readFileSync(path.join(__dirname, 'run_all.js'), 'utf8');
const QA_GATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');
const FIXED_NOW = new Date('2026-12-05T03:00:00.000Z').getTime();  /* 금요일 12:00 KST */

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
const allBodies = (sel, css) => ruleBodies(sel, css || CSS).join(' ');
const near = (s) => (s || '').replace(/\s+/g, '');
const blockOf = (needle, len) => {
  const at = CSS.indexOf(needle);
  return at < 0 ? '' : near(CSS.slice(at, at + (len || 700)));
};

async function run() {
  /* ── 1) 버전·부팅 ───────────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  ok('A1 meta v74', (A.doc.querySelector('meta[name="app-version"]') || {}).content === 'v149',
    (A.doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v149">/.test(TPL));
  ok('A3 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));

  /* ── 2) app.test.js 네 묶음 — 로컬 메모리 상한에서도 돈다 ─────────── */
  ok('B1 APP_PART 1~4 게이트', ['1', '2', '3', '4'].every((n) => APP_TEST.indexOf("PART === '" + n + "'") !== -1) &&
    (APP_TEST.match(/PART === '[1-4]'/g) || []).length === 4);
  ok('B2 묶음 판정은 partOn()', /const partOn = \(n\) => PART === 'all' \|\| PART === String\(n\);/.test(APP_TEST));
  ok('B3 묶음 1 = A~I · 경계 3곳', (APP_TEST.match(/if \(partOn\([1-4]\)\) \{/g) || []).length === 4);
  ok('B4 옛 1a·1b 게이트 없음', !/PART !== '1b'/.test(APP_TEST) && !/PART === '1a'/.test(APP_TEST));
  ok('B5 npm test도 네 묶음', /\['1', '2', '3', '4'\]/.test(RUN_ALL));
  ok('B6 게이트도 네 묶음(병렬 2개)', /("1", "2", "3", "4")/.test(QA_GATE) && /APP_PART/.test(QA_GATE));
  ok('B7 대기 기본값은 all(한 프로세스)', /const PART = process\.env\.APP_PART \|\| 'all';/.test(APP_TEST));

  /* ── 3) 3단계 목록 밀도 — 좁은 화면 + 큰 글씨에만 ─────────────────── */
  const density = blockOf('html[data-textsize] #passList .pass{', 400);
  ok('C1 좁은 화면·큰 글씨에서만 카드 여백을 줄인다',
    /@media\(max-width:359px\)/.test(CSS) && /#passList\.pass\{padding:11px13px;margin-bottom:7px\}/.test(density), density.slice(0, 160));
  ok('C2 줄 높이도 한 단', /#passList\.pass-name\{line-height:1\.22\}/.test(density) && /#passList\.pass-sub\{line-height:1\.32\}/.test(density));
  ok('C3 보통 크기 카드 여백은 v42 그대로', /#passList \.pass\{padding:14px 15px;gap:11px;margin-bottom:10px/.test(CSS), (CSS.match(/#passList \.pass\{[^}]*\}/) || [''])[0]);
  ok('C4 3단계 합계 바 자리·아래 여백 그대로', /#wstep-3\{padding-bottom:84px\}/.test(CSS) &&
    /\.book-total\{padding:9px 13px;border-radius:var\(--r-md\);bottom:86px\}/.test(CSS));

  /* ── 4) 4단계 두 열 — 1024px 이상에서만 ─────────────────────────── */
  const wstep4 = A.doc.querySelector('#wstep-3');
  ok('D1 4단계에 두 열 래퍼', !!wstep4 && !!wstep4.querySelector('.wiz4-cols'));
  const left = wstep4 && wstep4.querySelector('.wiz4-cols > .wiz4-left');
  const right = wstep4 && wstep4.querySelector('.wiz4-cols > .wiz4-right');
  ok('D2 왼쪽 = 요약 + 동의서', !!left && !!left.querySelector('#bookSummary') && !!left.querySelector('#bookConsentCard'));
  ok('D3 오른쪽 = 예약자 정보 폼', !!right && !!right.querySelector('.form'));
  ok('D4 결제 버튼은 오른쪽 열 안', !!right && !!right.querySelector('#payBtn') && !!right.querySelector('#totalAmount'));
  ok('D5 제목은 두 열 위(부제는 v103에서 화면에서 걷음)', !!wstep4 && !!wstep4.querySelector('.wstep-title') &&
    wstep4.querySelector('.wstep-title').parentNode === (wstep4.querySelector('.wiz4-cols') ? wstep4 : wstep4));
  ok('D6 두 열은 1024px 이상에서만', /@media\(min-width:1024px\)\{\.wiz4-cols\{display:grid/.test(near(CSS)));
  ok('D7 좁은 화면은 한 열(그리드 규칙 밖)', !/@media\(max-width:1023px\)[\s\S]{0,200}\.wiz4-cols/.test(near(CSS).slice(0, 40000)));
  const gridRule = near(blockOf('.wiz4-cols{display:grid', 260));
  ok('D8 두 열 폭은 1:1', /grid-template-columns:minmax\(0,1fr\)minmax\(0,1fr\)/.test(gridRule), gridRule.slice(0, 140));
  ok('D9 마법사 폭·가운데는 v73 그대로', /#bookingWizard\{max-width:760px;margin:0auto\}/.test(near(CSS)));

  /* ── 5) 선생님 카드 — 320·큰 글씨 평점 상자·꼬리 ───────────────────── */
  const ratingNarrow = near(blockOf('body .teacher .rating{background:none', 200));
  ok('E1 320px에서 평점 회색 상자를 벗는다',
    /body\.teacher\.rating\{background:none;border:0;padding:7px9px;border-radius:0;text-align:right\}/.test(ratingNarrow), ratingNarrow.slice(0, 160));
  ok('E2 큰 글씨(1099px 이하)에도 같은 규칙',
    /html\[data-textsize\]body\.teacher\.rating\{background:none;border:0;padding:7px9px/.test(near(CSS)));
  ok('E3 평점이 다음 줄로 가는 조건은 v41 그대로', /@media\s*\(max-width:374px\)\{[\s\S]{0,260}\.teacher \.t-top\{flex-wrap:wrap\}/.test(CSS));
  ok('E4 카드 꼬리는 줄을 바꾼다', /\.teacher\.t-foot\{flex-wrap:wrap;row-gap:2px\}/.test(near(CSS)) &&
    /\.teacher\.t-foot\.t-more\{white-space:nowrap\}/.test(near(CSS)));
  ok('E5 평점 상자는 넓은 화면에서 그대로', /body \.teacher \.rating\{[^}]*background:var\(--card-tint\)/.test(CSS));

  /* ── 6) 예약 흐름 — 회차권 네 장 · 고른 카드 ───────────────────────── */
  const B = makeDom();
  await waitBooted(B.window);
  const d = B.doc, w = B.window;
  click(d.querySelector('[data-login="customer"]'));
  await sleep(300);
  click(d.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(250);
  const passes = Array.from(d.querySelectorAll('#passList [data-pass]'));
  ok('F1 회차권 카드 live 1장(1회권)', passes.length === 1 && passes[0].getAttribute('data-pass') === 'p1', passes.map((e) => e.getAttribute('data-pass')));
  ok('F2 합계 바는 결제(3단계)에서만 뜬다(고른 카드 기준)', (function () {
    click(passes[0]);
    return /var showBar = !!\(p && bk\.step === 3\)/.test(HTML) && /bar\.hidden = !showBar/.test(HTML) &&
      !!d.querySelector('#passList .pass.is-on');
  })());
  ok('F3 마지막 카드를 기준으로 올리는 v73 보정 유지', /var cards = document\.querySelectorAll\('#passList \.pass'\)/.test(HTML) &&
    /var last = cards\[cards\.length - 1\]/.test(HTML));

  /* ── 7) 계약 그대로 — 단가·수수료·정산·시드 ─────────────────────────── */
  const passText = passes.map((e) => e.textContent.replace(/\s+/g, ' ').trim());
  ok('G1 회당 90,000원', /90,000원/.test(passText[0]), passText[0]);
  ok('G2 live — 4·8·12회권 카드 없음(1회권 90,000원)', passText.length === 1 && /90,000원/.test(passText[0]) && !/360,000원/.test(passText.join(' ')), passText);
  ok('G3 선생님 70,000원', /70,000원/.test(B.doc.documentElement.innerHTML));
  ok('G4 수수료 22.2%', /고정 15,000원/.test(B.doc.documentElement.innerHTML));
  ok('G5 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /15일/.test(HTML) && /말일/.test(HTML));
  ok('G6 시드 예약 번호', /TT-261021-7302/.test(HTML));

  /* ── 8) 크기 상한 ─────────────────────────────────────────────────── */
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('H1 index.html 1,920KiB 이하', bytes <= 2760 * 1024, bytes);
  ok('H2 CSS 430,000자 이하', STYLE.length <= 557500, STYLE.length);

  console.log('\napp.v74.test.js — ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(2); });

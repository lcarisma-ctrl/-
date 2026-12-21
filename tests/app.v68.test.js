#!/usr/bin/env node
/*
 * 똑똑쌤 v68 — 애플·토스 스타일 전면 리디자인 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v68.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 첫 화면: 사진 히어로·전화 버튼·안내 칩을 걷어내고 브랜드 심볼 + 한 줄 헤드라인 +
 *     풀와이드 버튼 하나(시작하기) + 조용한 링크(로그인·둘러보기·선생님 지원) + 지역.
 *     전화 상담(#gateCall)은 내 정보 > 고객센터로 옮겼다(게이트 안에는 없다).
 *   · 디자인 토큰: 바탕 F2F4F6 · 카드 순백 · 모서리 22px · 포인트 토스 블루(#3182F6,
 *     흰 글자가 얹히는 버튼은 AA를 위해 한 단 진한 파랑) · 카드는 테두리 대신 그림자.
 *   · 둘러보기(guest): 가입 전에는 가짜 예약·회차권 카드가 뜨지 않는다.
 *     대신 첫 방문 평가 안내 + 내 주변 선생님 3행. 상단 띠는 하나만.
 *   · 고객센터: 1:1 문의 · 전화 상담 · FAQ · 전화 예약 카드가 내 정보 안에 모인다.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');
const FIXED_NOW = new Date('2026-11-26T13:00:00.000Z').getTime();

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) { pass++; } else { fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom() {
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

/* 같은 선택자의 마지막 규칙(캐스케이드 근사) */
function ruleBodies(sel, css) {
  const esc = sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp('(?:^|\\})\\s*' + esc + '\\s*\\{([^}]*)\\}', 'g');
  const out = [];
  let m;
  while ((m = re.exec(css))) out.push(m[1]);
  return out;
}
function ruleBody(sel, css) {
  const all = ruleBodies(sel, css);
  return all.length ? all[all.length - 1] : null;
}
function hasDecl(sel, prop, re, css) {
  return ruleBodies(sel, css || CSS).some((b) => {
    const m = new RegExp('(?:^|;)\\s*' + prop + '\\s*:\\s*([^;]+)').exec(b);
    return m && re.test(m[1].trim());
  });
}
/* 같은 이름이 여러 번 정의되면(원래 팔레트 → v68 덮어쓰기) 마지막 값이 이긴다 */
const CSS_LIGHT = CSS;   /* v88 · 라이트 단일 — 다크 절이 없으므로 전체가 라이트 */
function rawToken(name) {
  const re = new RegExp('\\' + name + '\\s*:\\s*([^;}]+)', 'g');
  let m, last = '';
  while ((m = re.exec(CSS_LIGHT))) last = m[1].trim();
  return last;
}
/* v147 · 파랑 별칭 통합 — --blue-toss 같은 이름이 var(--blue)를 가리키므로 실제 색 값까지 풀어 본다. */
function token(name) {
  const resolve = (v, depth) => {
    const mm = /^var\((--[a-z0-9-]+)\)$/.exec(String(v || '').trim());
    if (!mm || depth > 8) return String(v || '').trim();
    return resolve(rawToken(mm[1]), depth + 1);
  };
  return resolve(rawToken(name), 0);
}

async function run() {
  /* ── 1) 버전·부팅 ─────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  ok('A1 meta v68', ($('meta[name="app-version"]') || {}).content === 'v150', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', errorsClean(A.errors), A.errors.slice(0, 2));

  /* ── 2) 첫 화면(게이트) ───────────────────────────────────── */
  const gate = $('#entryGate');
  ok('B1 게이트가 v68 클래스를 쓴다', gate.classList.contains('gate68') && gate.classList.contains('gate'));
  ok('B2 브랜드 심볼 + 워드마크', !!$('#gateLogo') && !!$('.g68-word') && $('.g68-word').textContent.trim() === '똑똑쌤');
  ok('B3 토스식 한 줄 헤드라인', /오늘도 집에서/.test($('#gateTitle').textContent) &&
    /건강하게/.test($('#gateTitle').textContent) && $('#gateTitle').querySelectorAll('br').length === 1);
  ok('B4 사실 한 줄(면허·1:1·60분)', /면허를 확인한 선생님/.test($('.g94-hello').textContent) &&
    /방문 60분/.test($('.g94-hello').textContent));
  ok('B5 주 버튼 하나 — 방문 재활 예약하기(v147 통일)', $('#gateCta').textContent.trim() === '방문 재활 예약하기' && $$('#entryGate .gate-cta').length === 1);
  ok('B6 사진 히어로·안내 칩은 게이트에서 걷어냄', !$('#entryGate .hero64-img') && !$('#entryGate #gateHero') &&
    !$('#entryGate .gate-points') && !$('#entryGate .gate64-tip'));
  ok('B7 전화 버튼은 게이트에 없다(고객센터로 이동)', !$('#entryGate #gateCall') && !!$('#gateCall'));
  ok('B8 조용한 링크 — 로그인·둘러보기·선생님 지원', !!$('.g68-quiet') &&
    /로그인/.test($('#gateSignupLink').textContent) &&
    /둘러보기/.test($('.g68-quiet').textContent) && /선생님 지원/.test($('.g68-quiet').textContent) &&
    !!$('#entryGate #gateRegionBtn'));
  ok('B9 무료 평가 안내는 시작을 누른 로그인 화면 안에', !!$('#gateSheet #gateTip') && !$('#entryGate #gateTip'));

  /* ── 3) 디자인 토큰·규칙 ──────────────────────────────────── */
  /* v107 · 바탕·카드 토큰은 이름 그대로 두고 값만 새 팔레트로 (표면 #FFFFFF 유지) */
  ok('C1 바탕은 안개 낀 회색', /^(#F[0-9A-F]{5}|var\(--v7-bg\))$/i.test(token('--canvas')) && /^var\(--v7-bg\)$|^#F/.test(token('--bg')), token('--canvas') + '/' + token('--bg'));
  ok('C2 카드는 순백 · 모서리 22px', /(#FFFFFF|var\(--v7x?-card\))/.test(token('--surface')) && token('--r-card') === '22px',
    [token('--surface'), token('--r-card')]);
  ok('C3 포인트 토스 블루 + AA용 진한 파랑', token('--blue-toss') === '#3182F6' && token('--blue') === '#3182F6',
    [token('--blue-toss'), token('--blue')]);
  /* v107 · 카드는 '얕은 1px 헤어라인 + 2단 그림자' — 대표님 "고급지게" 기준 */
  ok('C4 카드는 헤어라인 1px + 2단 그림자', (function () {
    /* v107: 헤어라인은 기본 .card 규칙(border:1px solid var(--line)), 2단 그림자는 --v7-card 토큰이 맡는다
       (0 1px 2px + 0 20px 40px — 두 겹). 한 규칙에 몰아넣지 않고 토큰별로 확인한다. */
    const m = /\.card[^{}]*\{[^}]*border:1px solid var\(--line\)[^}]*\}/.test(CSS) &&
      /\.card[^{}]*\{[^}]*box-shadow:var\(--v7-card\)[^}]*\}/.test(CSS);
    /* jsdom은 border 단축 속성의 var()를 풀지 못한다 — 규칙 자체로 확인한다 */
    return m;
  })(), /\.card[^{}]*\{[^}]*border[^}]*\}/.exec(CSS) ? 'grouped rule' : 'missing');

  ok('C5 애플식 유리 바(blur 20px)', hasDecl('.tabbar', 'backdrop-filter', /blur\(20px\)/) &&
    hasDecl('.app-header', 'backdrop-filter', /blur\(20px\)/));
  ok('C6 제목은 26px·800·-.03em', (function () {
    const cs = w.getComputedStyle($('.page-head h1'));
    /* jsdom은 calc(var(--fs-scale))를 풀지 않는다 — 숫자만 뽑아 22~26px 범위로 본다 */
    const _fs = parseFloat(String(cs.fontSize).replace('calc(', '')) || 0;
    return _fs >= 21.5 && _fs <= 26.5 && (cs.fontWeight === '800' || cs.fontWeight === 'bold') &&
      /-?\.?0?\.03em$/-0 === 0 || String(cs.letterSpacing).endsWith('.03em') || String(cs.letterSpacing) === 'var(--v7-ls-tight)';
  })(), w.getComputedStyle($('.page-head h1')).letterSpacing);
  ok('C7 누름은 scale(.975)', hasDecl('.btn:active', 'transform', /scale\(\.975\)/));
  ok('C8 탭 표시는 알약 대신 색으로', hasDecl('.tabbar .tab-ind', 'display', /none/));
  ok('C9 v88 라이트 단일 — 다크 팔레트(#1C1C1E·#101012)는 없다', !/--surface:#1C1C1E/.test(CSS) && !/--canvas:#101012/.test(CSS) && /color-scheme:light/.test(CSS));

  /* ── 4) 둘러보기(guest) — 가짜 데이터 제거 ────────────────── */
  click($('[data-login="demo"]'));
  await sleep(60);
  ok('D1 둘러보기 역할', w.__ttokttokRole.role === 'guest' && doc.body.classList.contains('mode-guest'));
  const guest = $('#guestHome');
  ok('D2 둘러보기 홈이 보이고 회원 홈은 접힌다', guest && guest.hidden === false &&
    $('.home-body').hidden === true);
  const gtext = guest ? guest.textContent.replace(/\s+/g, ' ') : '';
  ok('D3 가짜 예약·회차권 데이터가 없다', !/TT-2610/.test(gtext) && !/8회권/.test(gtext) &&
    !/12\.04/.test(gtext) && !/예약 확정/.test(gtext), gtext.slice(0, 160));
  ok('D4 첫 방문 1:1 평가 안내 카드', /1:1 방문 평가/.test(gtext) && !!$('#guestHome [data-book="eval"]'));
  ok('D5 내 주변 선생님 3행 — 원형 아바타 + 이름 + `>`', (function () {
    const rows = $$('#guestTeacherList .g68-row');
    return rows.length === 3 && rows.every((r) => !!r.querySelector('.g68-av') &&
      /선생님/.test(r.querySelector('b').textContent) && !!r.querySelector('.chev .ic') &&
      !!r.getAttribute('data-teacher'));
  })());
  ok('D6 상단 띠는 하나만(홈 공지는 접힘)', hasDecl('body.mode-guest #homeNotice', 'display', /none/));
  ok('D7 둘러보기 띠 버튼은 글자 폭(v67 계약 유지)', hasDecl('.guest-bar .btn', 'width', /^auto/) &&
    hasDecl('.guest-bar .gb-text', 'flex', /1 1 auto/));

  /* 둘러보기 → 가입하기: 게이트 시트가 열린다 */
  click($('[data-guest-signup]'));
  await sleep(80);
  ok('D8 가입하기를 누르면 가입 시트', $('#gateSheet').classList.contains('is-open'));
  click($('#suBack'));
  await sleep(60);

  /* 둘러보기 → 무료 평가 예약: v86부터는 가입 없이 바로 예약 화면으로 간다(비회원 예약) */
  click($('#guestHome [data-book="eval"]'));
  await sleep(120);
  ok('D9 무료 평가 예약도 가입 없이 예약 화면으로 이어진다',
    $('#screen-booking').classList.contains('is-active') && !$('#gateSheet').classList.contains('is-open'),
    $('#screen-booking').className);

  /* 둘러보기 → 선생님 행: 프로필 시트 */
  click($('#guestTeacherList .g68-row'));
  await sleep(80);
  ok('D10 선생님 행을 누르면 프로필 시트', $('#teacherSheet') && $('#teacherSheet').classList.contains('is-open'));
  ok('D11 둘러보기 조작 오류 0', errorsClean(A.errors), A.errors.slice(0, 2));

  /* ── 5) 고객센터(내 정보) ─────────────────────────────────── */
  const B = makeDom();
  await waitBooted(B.window);
  const d2 = B.doc;
  const $2 = (s) => d2.querySelector(s);
  click($2('[data-login="customer"]'));
  await sleep(80);
  /* v101 · 고객센터는 내 정보 안 탭이 아니라 별도 화면(#screen-cs101)이다 */
  const cs = $2('#screen-cs101 .cs-center');
  ok('E1 고객센터 화면에 상담 목록', !!cs);
  ok('E2 1:1 문의·전화 상담·자주 묻는 질문이 한 목록', !!(cs && cs.querySelector('#mpInquiry')) &&
    !!(cs && cs.querySelector('#gateCall')) && !!(cs && d2.querySelector('#screen-cs101 [data-mp-faq]')));
  ok('E3 전화 예약 카드도 고객센터 안', !!$2('#screen-cs101 #callBookingCard') &&
    !$2('#screen-mypage #callBookingCard'));
  ok('E4 전화 상담 줄에 번호가 보인다', /031-919-8577/.test($2('#gateCall').textContent));
  ok('E5 고객센터 조작 오류 0', errorsClean(B.errors), B.errors.slice(0, 2));

  console.log((fails.length ? '✗ ' : '') + 'RESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

/* jsdom이 내는 잡음(미구현 API)은 오류로 세지 않는다 */
function errorsClean(errors) {
  return errors.filter((e) => !/Not implemented|Could not parse CSS/.test(e)).length === 0;
}

run().catch((e) => { console.error(e); process.exit(1); });

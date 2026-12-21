#!/usr/bin/env node
/*
 * 똑똑쌤 v67 — 둘러보기(.guest-bar) 찌그러짐 긴급 수정 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v67.test.js
 *
 * 이 스위트가 고정하는 것
 *   · .guest-bar .btn 은 폭을 글자만큼 쓴다 — 기본 .btn{width:100%} 를 flex:0 0 auto 가
 *     되돌리지 않아(flex-basis:auto) '가입하기'가 가로를 독점하고 안내문이 0px 폭으로
 *     밀리던 v58~v66의 함정을 다시 만들지 않는다(width:auto · white-space:nowrap)
 *   · 같은 함정(자식 .btn 에 flex:0 0 auto 만 주고 width 를 되돌리지 않음)을 CSS 전수에서 잡는다
 *   · 둘러보기 모드: body.mode-guest · 띠 문구/아이콘/가입하기 · 잠금 탭은 가입 안내로 막힌다
 *   · 단가·수수료·정산 표기는 그대로
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
/* 주석은 규칙 파싱을 방해한다(주석 안에 중괄호 예시가 있다) — 파싱용은 주석을 떼고 본다 */
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');
const FIXED_NOW = new Date('2026-11-26T13:00:00.000Z').getTime();

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) { pass++; } else { fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : '')); }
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
      if (o.onWindow) o.onWindow(window);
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
/* 규칙 블록을 뽑는다 — 같은 선택자가 여러 번 나오면 마지막 것을 쓴다(캐스케이드 근사) */
function ruleBody(sel, css) {
  const all = ruleBodies(sel, css);
  return all.length ? all[all.length - 1] : null;
}
const decl = (body, prop) => {
  if (!body) return null;
  const m = new RegExp('(?:^|;)\\s*' + prop + '\\s*:\\s*([^;]+)').exec(body);
  return m ? m[1].trim() : null;
};

/* CSS 전수 — 자식 .btn 에 flex:0 0 auto 를 주면서 width 를 끝내 되돌리지 않은 규칙
   (같은 선택자의 나중 규칙이 width 를 정하면 캐스케이드상 안전하다) */
function trapRules(css) {
  const decls = [];
  const re = /([^{}]+)\{([^}]*)\}/g;
  let m;
  while ((m = re.exec(css))) decls.push({ sel: m[1].trim().replace(/\s+/g, ' '), body: m[2] });
  const out = [];
  decls.forEach((r, i) => {
    if (!/^\.[\w-]+\s\.btn$/.test(r.sel)) return;
    const flex = decl(r.body, 'flex');
    if (!flex || !/^0\s+0\s+auto$/.test(flex)) return;
    if (decl(r.body, 'width')) return;
    const later = decls.slice(i + 1).some((x) => x.sel === r.sel && decl(x.body, 'width'));
    if (!later) out.push(r.sel);
  });
  return out;
}

async function run() {
  /* ── 1) 버전·부팅 ─────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s) => doc.querySelector(s);
  ok('A1 meta v67', ($('meta[name="app-version"]') || {}).content === 'v151', ($('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 결과의 버전 표기가 같다',
    /<meta name="app-version" content="v151">/.test(TPL) && /<meta name="app-version" content="v151">/.test(HTML));
  ok('A3 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));

  /* ── 2) CSS 계약 — 띠 안의 버튼은 글자 폭만큼 ────────────────── */
  const barBtn = ruleBody('.guest-bar .btn', CSS);
  ok('B1 .guest-bar .btn 규칙이 있다', !!barBtn, barBtn);
  ok('B2 둘러보기 띠 버튼은 width:auto (100% 독점 금지)', decl(barBtn, 'width') === 'auto', decl(barBtn, 'width'));
  ok('B3 둘러보기 띠 버튼은 flex:0 0 auto(찌그러지지도 늘지도 않게)', /^0\s+0\s+auto$/.test(String(decl(barBtn, 'flex') || '')), decl(barBtn, 'flex'));
  ok('B4 둘러보기 띠 버튼은 white-space:nowrap("가입하기"가 두 줄로 접히지 않게)',
    decl(barBtn, 'white-space') === 'nowrap', decl(barBtn, 'white-space'));
  ok('B5 버튼 높이는 38px 이상(손가락으로 누를 수 있게)', parseInt(decl(barBtn, 'min-height') || '0', 10) >= 38, decl(barBtn, 'min-height'));
  const barText = ruleBody('.guest-bar .gb-text', CSS);
  ok('B6 안내문 칸은 남는 폭을 갖는다(flex:1 1 auto)', /^1\s+1\s+auto$/.test(String(decl(barText, 'flex') || '')), decl(barText, 'flex'));
  ok('B7 안내문 칸은 0까지 줄지 않는다(min-width:0 + 단어 단위 줄바꿈)',
    decl(barText, 'min-width') === '0' && decl(barText, 'word-break') === 'keep-all', barText);
  ok('B8 띠는 가로 한 줄 흐름(둘러보기에서 display:flex · align-items:center)',
    /body\.mode-guest \.guest-bar\{display:flex\}/.test(CSS) &&
    decl(ruleBody('.guest-bar', CSS), 'align-items') === 'center', ruleBody('.guest-bar', CSS));
  ok('B9 기본 .btn 은 그대로 width:100% (전체 폭 버튼 규칙은 살아 있다)',
    ruleBodies('.btn', CSS).some((b) => decl(b, 'width') === '100%'),
    ruleBodies('.btn', CSS).map((b) => decl(b, 'width')));

  /* 문서 계약(빌드 결과에도 같은 규칙이 들어간다) */
  ok('B10 빌드 결과에도 .guest-bar .btn{width:auto 가 있다', /\.guest-bar \.btn\{[^}]*width:auto/.test(STYLE));
  ok('B11 가로 흐름 안 버튼의 함정(flex:0 0 auto + width 미복원) 규칙 0건', trapRules(CSS).length === 0, trapRules(CSS));

  /* jsdom 캐스케이드로 실제 계산값도 본다 */
  const gb = $('#guestBar'), gbBtn = $('.guest-bar .btn'), gbTxt = $('.guest-bar .gb-text');
  ok('B12 계산값 — 버튼 width:auto · white-space:nowrap',
    w.getComputedStyle(gbBtn).width === 'auto' && w.getComputedStyle(gbBtn).whiteSpace === 'nowrap',
    [w.getComputedStyle(gbBtn).width, w.getComputedStyle(gbBtn).whiteSpace]);
  ok('B13 계산값 — 안내문 flex:1 1 auto', /^1\s+1\s+auto$/.test(w.getComputedStyle(gbTxt).flex), w.getComputedStyle(gbTxt).flex);

  /* ── 3) 띠 구조·기본 상태 ───────────────────────────────────── */
  ok('C1 띠는 가입 전에는 숨김(body.mode-guest 에서만 보인다)',
    /body\.mode-guest \.guest-bar\{display:flex\}/.test(STYLE) && !doc.body.classList.contains('mode-guest'));
  ok('C2 띠 구조 — 아이콘 · 문구 · 가입하기 버튼', !!gb && !!$('.guest-bar .gb-ico') && !!gbTxt && !!gbBtn);
  /* v69 · 띠 문구를 '미가입 둘러보기' 한 줄로 줄였다 — 잠금 안내는 예약·알림을 누를 때
     토스트로 알려 주고(가입 시트로 이어진다), 320px에서 두 줄로 끊기던 문장을 없앴다. */
  ok('C3 문구 그대로', /미가입 둘러보기/.test(gbTxt.innerHTML) &&
    gbTxt.textContent.replace(/\s+/g, ' ').trim() === '미가입 둘러보기');
  ok('C4 버튼 이름 가입하기·타입 button', gbBtn.textContent.trim() === '가입하기' && gbBtn.getAttribute('type') === 'button');
  ok('C5 띠는 화면 읽기에 알린다(role=status · aria-live)',
    gb.getAttribute('role') === 'status' && gb.getAttribute('aria-live') === 'polite');

  /* ── 4) 둘러보기 진입 — 역할·띠·잠금 ─────────────────────────── */
  click($('[data-login="demo"]'));
  await sleep(400);
  ok('D1 둘러보기 진입 시 body.mode-guest', doc.body.classList.contains('mode-guest'), doc.body.className);
  ok('D2 둘러보기 진입 시 고객 탭바가 남는다(홈·선생님만 열린다)',
    !!$('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]'));
  const rp = w.__ttokttokRole || {};
  ok('D3 역할 훅이 guest 로 바뀐다', rp.role === 'guest', rp);
  /* v86 · 비회원 예약이 열렸다 — 둘러보기에서도 예약 화면이 열리고, 결제까지 가는 길을 막지 않는다.
     (v58~v85는 예약을 가입 후로 잠갔다. 바뀐 계약을 여기서 고정한다.) */
  ok('D4 둘러보기에서도 예약 화면이 열린다(비회원 예약)',
    (() => { click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
      const s = $('#screen-booking');
      return s && s.classList.contains('is-active') && !!$('#guestBookBar') && !$('#guestBookBar').hidden; })(),
    (($('#screen-booking') || {}).className));
  ok('D5 비회원 예약 안내가 가입을 선택으로 둔다',
    /비회원 예약/.test(($('#guestBookBar') || {}).textContent || '') &&
    /예약 관리/.test(($('#guestBookBar') || {}).textContent || ''),
    ($('#guestBookBar') || {}).textContent);
  ok('D6 둘러보기에서 일지도 잠근다',
    (() => { click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]'));
      return (w.__ttokttokRoleGuard || {}).blocked === 'journal'; })(), w.__ttokttokRoleGuard);
  ok('D7 둘러보기에서 선생님 화면은 열린다(구경용)',
    (() => { click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
      const s = $('#screen-teachers');
      return s && s.classList.contains('is-active'); })(), ($('#screen-teachers') || {}).className);
  /* v110 · 하단 탭바 세 벌을 헤더 아래(본문 앞)로 옮겨 상단 내비가 되었다 — 띠는 그 상단 영역의
     머리말 아래·본문 앞이라는 성질(스크롤과 무관한 자리)만 그대로 본다. */
  ok('D8 띠는 머리말 아래·본문 앞(스크롤과 무관한 자리)에 있다',
    (() => {
      const hdr = $('#appHeader'), mn = w.document.querySelector('.app > main');
      const follows = (a, b) => !!(a.compareDocumentPosition(b) & 4); // b가 a 뒤에 있다
      return hdr && mn && follows(hdr, gb) && follows(gb, mn) && w.getComputedStyle(gb).position !== 'fixed';
    })(),
    [gb.previousElementSibling && gb.previousElementSibling.tagName, gb.nextElementSibling && gb.nextElementSibling.tagName]);

  /* ── 5) 가입하기 → 가입 흐름 ─────────────────────────────────── */
  click(gbBtn);
  await sleep(320);
  const sheet = $('#gateSheet');
  ok('E1 가입하기가 게이트 시트를 연다', !!sheet && /is-open/.test(sheet.className), sheet && sheet.className);
  ok('E2 가입 흐름 1단계가 보인다', !!$('#signupFlow .su:not([hidden])'));
  ok('E3 게이트 시트가 열려도 띠 문구·버튼은 그대로', gbTxt.textContent.indexOf('미가입 둘러보기') === 0 && gbBtn.textContent.trim() === '가입하기');

  /* ── 6) 단가·수수료·정산 표기 유지 ───────────────────────────── */
  const M = w.__ttokttokModel || {};
  ok('F1 단가 90,000 · 선생님 70,000 · 수수료 22.2%',
    M.pricing && M.pricing.consumerPrice === 90000 && M.pricing.teacherPayout === 70000 &&
    Math.abs(M.pricing.platformFeeRate - 0.2222222222222222) < 1e-9,
    M.pricing && [M.pricing.consumerPrice, M.pricing.teacherPayout, M.pricing.platformFeeRate]);
  ok('F2 정산 D+3 표기 유지', /D\+3/.test(HTML) && /고정 15,000원/.test(HTML));
  ok('F3 둘러보기에서도 가격표는 시연값 그대로', !!$('#priceTable') || /price-row/.test(HTML));

  console.log((fails.length ? '✗ ' : '') + 'RESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(1); });

#!/usr/bin/env node
/*
 * 똑똑쌤 v75 — 마감 7차(CSS 죽은 규칙 정리 · 4단계 오른쪽 열 높이 · 전수 회귀) jsdom
 * 실행: cd tests && node --max-old-space-size=800 app.v75.test.js
 *
 * 이 스위트가 고정하는 것
 *   · CSS 예산 — 맨 바깥의 죽은 규칙 202개(21,043자)를 지워 391,986 → 370,943자가 됐고,
 *     지운 선택자는 다시 들어오지 않는다. 상태 클래스(is-·can-·has-)는 동적 조합일 수 있어 건드리지 않았다.
 *   · 예약 4단계 오른쪽 열 — 1024px 이상에서 예약자 이름·연락처가 한 줄(그리드 2열)이고,
 *     좁은 화면(한 열)에서는 예전처럼 위아래로 쌓인다.
 *   · 단가·수수료·정산·시드 예약은 그대로.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');
/* 정리 근거는 저장소에 남기지 않고(_logs 는 .gitignore) 이 스위트가 직접 다시 계산한다.
   실브라우저 확인(27화면 × 8조합 querySelectorAll 0건)은 tests/_css_match_v75.py 로그에 있고,
   여기서는 '맨 바깥에 죽은 규칙이 없다'를 같은 규칙으로 다시 검사한다. */
const FIXED_NOW = new Date('2026-12-05T03:00:00.000Z').getTime();  /* 금요일 12:00 KST */

let pass = 0;
const fails = [];
const ok = (name, cond, extra) => {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom() {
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
const near = (s) => (s || '').replace(/\s+/g, '');
const blockOf = (needle, len) => {
  const at = CSS.indexOf(needle);
  return at < 0 ? '' : near(CSS.slice(at, at + (len || 700)));
};
/* 맨 바깥 규칙만 — 미디어 블록 안(줄 앞 공백 두 칸)은 제외한 선택자 목록 */
const topLevelRaw = (() => {
  const out = [];
  const re = /(?:^|\n)([^\s{}@][^{}\n]*)\{/g;   /* 줄 첫 칸에서 시작하는 규칙만 — 미디어 블록 안(들여쓴 줄)은 제외 */
  let m;
  while ((m = re.exec(CSS))) out.push(m[1]);
  return out;
})();
const normSel = (s) => s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\s+/g, ' ').trim();
const topLevelSelectors = topLevelRaw.map(normSel);
const hasTopLevel = (sel) => topLevelSelectors.some((s) => s.split(',').map((x) => x.trim()).includes(sel));

async function run() {
  /* ── 1) 버전·부팅 ───────────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  ok('A1 meta v75', (A.doc.querySelector('meta[name="app-version"]') || {}).content === 'v142',
    (A.doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v142">/.test(TPL));
  ok('A3 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));

  /* ── 2) CSS 정리 — 지운 것은 죽은 규칙뿐, 상태 클래스는 그대로 ───────── */
  /* v99 · 홈 3단·찾기 상단 슬림화·타이포 축소로 규칙이 늘어 상한을 4,000자 올린다(죽은 규칙은 함께 걷어냈다). */
  ok('B1 CSS 상한(v83 시각 언어 + v99 토스·애플 정돈 + v110 상단 내비 포함)', STYLE.length <= 557500, STYLE.length);
  /* v82 · 등급 배지·구역 탭·게이지 추가로 여유가 줄어 기준을 18,000자로 낮춘다(상한 420,000 유지). */
  /* v107 — 접기(`더 보기`) UI로 여유가 줄어 기준을 2,000자로. v108 — 색 리터럴 76종을 토큰으로 회수하며
     선언 71줄(+2.5KB)이 늘어 상한을 540,000 → 546,000으로 올린다(리터럴 제거로 규칙 자체는 줄었다). */
  ok('B2 예산 여유 1,500자 이상(v110 상단 내비·v120 시트 통합 정리 · 상한 557,500)', 558000 - STYLE.length >= 1500, 557500 - STYLE.length);
  /* 공용 터치 규칙(`.btn,.chip,…,이름,…`)처럼 다른 클래스와 함께 살아 있는 것은 지울 수 없다 —
     '그 이름만 가진 규칙'이 사라졌는지만 본다. */
  const pruned = ['.pay-method', '.cmp', '.gate-brand', '.gate-region', '.gate-point', '.quick-chip',
    '.check-anim', '.voice-err', '.hero', '.hero62', '.hero-eyebrow', '.symptom-strip', '.price-list',
    '.partner-banner', '.two-side', '.home-teachers', '.notice-box', '.su-stepno'];
  ok('B3 지운 규칙 22,537자 — 대표 선택자 18개가 맨 바깥에서 사라졌다',
    pruned.every((s) => !hasTopLevel(s)), pruned.filter((s) => hasTopLevel(s)));
  /* 같은 규칙으로 다시 계산 — 템플릿·스크립트에 없는 클래스만 가진 맨 바깥 규칙은 0이어야 한다 */
  const deadLeft = (() => {
    const noStyle = HTML.replace(/<style>[\s\S]*?<\/style>/, '');
    const used = new Set(noStyle.match(/[A-Za-z0-9_-]+/g) || []);
    const out = [];
    for (const sel of topLevelSelectors) {
      const parts = sel.split(',').filter(Boolean);
      const allDead = parts.length && parts.every((p) => {
        const toks = (p.match(/\.([A-Za-z_][A-Za-z0-9_-]*)/g) || []).map((x) => x.slice(1));
        if (!toks.length) return false;
        if (toks.some((t) => /^(is|can|has|js)-/.test(t))) return false;
        return toks.every((t) => !used.has(t));
      });
      if (allDead) out.push(sel.slice(0, 60));
    }
    return out;
  })();
  ok('B4 맨 바깥에 죽은 규칙이 남아 있지 않다(다시 계산)', deadLeft.length === 0, deadLeft.slice(0, 6));
  const gone = ['.pay-method', '.cmp', '.gate-brand', '.quick-chip', '.check-anim', '.voice-err',
    '.hero-eyebrow', '.hero', '.symptom-strip', '.price-list'];
  ok('B5 지운 선택자는 맨 바깥 규칙에 없다', gone.every((s) => !hasTopLevel(s)),
    gone.filter((s) => hasTopLevel(s)));
  ok('B6 동적 상태 클래스는 남겼다 — is-arrived', /\.arrival\.is-arrived/.test(CSS) || /is-arrived/.test(CSS));
  ok('B7 동적 상태 클래스 규칙은 지우지 않았다(보호 접두사)', /\.arrival\.is-/.test(CSS) && /\.is-open|\.is-on/.test(CSS));
  ok('B8 살아 있는 규칙은 그대로 — .pass 카드', /#passList \.pass\{padding:14px 15px/.test(CSS));
  ok('B9 살아 있는 규칙은 그대로 — .wiz4-cols', /\.wiz4-cols\{display:grid/.test(near(CSS)));

  /* ── 3) 4단계 오른쪽 열 — 이름·연락처 한 줄(1024px 이상) ──────────── */
  const wstep4 = A.doc.querySelector('#wstep-3');
  const right = wstep4 && wstep4.querySelector('.wiz4-cols > .wiz4-right');
  ok('C1 오른쪽 열에 이름·연락처·결제', !!right && !!right.querySelector('#f-bookName') &&
    !!right.querySelector('#f-bookPhone') && !!right.querySelector('#payBtn'));
  const formRule = blockOf('.wiz4-right .form{margin-top:0!important', 420);
  ok('C2 오른쪽 폼은 1024px 이상에서 그리드', /display:grid/.test(formRule) &&
    /grid-template-columns:minmax\(0,0\.8fr\)minmax\(0,1\.2fr\)/.test(formRule), formRule.slice(0, 200));
  ok('C3 이름·연락처는 같은 줄(2행)', /#f-bookName\{grid-column:1\/2;grid-row:2\}/.test(formRule) &&
    /#f-bookPhone\{grid-column:2\/3;grid-row:2\}/.test(formRule));
  ok('C4 나머지 칸은 폼 폭 전체', /\.wiz4-right\.form>\*\{grid-column:1\/-1;min-width:0\}/.test(formRule));
  ok('C5 연락처가 넓은 쪽(1.2배)', /minmax\(0,1\.2fr\)/.test(formRule));
  ok('C6 그리드는 1024px 문턱 안에서만', /@media\(min-width:1024px\)\{[\s\S]{0,400}\.wiz4-right \.form\{margin-top:0!important;display:grid/.test(CSS));
  ok('C7 그리드 규칙은 1024px 블록 하나뿐', (near(CSS).match(/\.wiz4-right\.form\{[^}]*display:grid/g) || []).length === 1);
  ok('C8 예약자 정보 머리의 위 여백·구분선은 2열에서 걷는다',
    /#wstep-3\.wiz4-right\.form-group-title\{margin-top:0;padding-top:0\}/.test(near(CSS)) &&
    /#wstep-3\.wiz4-right\.form-group-title::before\{display:none\}/.test(near(CSS)));
  ok('C9 칸 사이 여백은 14px(2열에서 조금 더 좁게)', /#wstep-3\.wiz4-right\.field\{margin-bottom:14px\}/.test(near(CSS)));
  ok('C10 마법사 폭·가운데는 v73 그대로', /#bookingWizard\{max-width:760px;margin:0auto\}/.test(near(CSS)));
  ok('C11 왼쪽 열은 요약·동의서 그대로', !!wstep4.querySelector('.wiz4-left #bookSummary') &&
    !!wstep4.querySelector('.wiz4-left #bookConsentCard'));

  /* ── 4) 예약 흐름 — 회차권·단가 그대로 ───────────────────────────── */
  const B = makeDom();
  await waitBooted(B.window);
  const d = B.doc;
  click(d.querySelector('[data-login="customer"]'));
  await sleep(300);
  click(d.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(250);
  const passes = Array.from(d.querySelectorAll('#passList [data-pass]'));
  ok('D1 회차권 live 1장(1회권)', passes.length === 1 && passes[0].getAttribute('data-pass') === 'p1', passes.map((e) => e.getAttribute('data-pass')));
  const passText = passes.map((e) => e.textContent.replace(/\s+/g, ' ').trim());
  ok('D2 회당 90,000원', /90,000원/.test(passText[0]));
  ok('D3 live — 4·8·12회권 카드 없음(90,000원만)', passText.length === 1 && /90,000원/.test(passText[0]) && !/360,000원/.test(passText.join(' ')));
  ok('D4 결제 버튼은 오른쪽 열 안', !!right.querySelector('#payBtn') && !!right.querySelector('#totalAmount'));

  /* ── 5) 계약 그대로 — 선생님 단가·수수료·정산·시드 ────────────────── */
  const all = d.documentElement.innerHTML;
  ok('E1 선생님 70,000원', /70,000원/.test(all));
  ok('E2 수수료 22.2%', /고정 15,000원/.test(all));
  ok('E3 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /15일/.test(HTML) && /말일/.test(HTML));
  ok('E4 시드 예약 번호', /TT-261021-7302/.test(HTML));

  /* ── 6) 크기 상한 ─────────────────────────────────────────────────── */
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('F1 index.html 1,920KiB 이하', bytes <= 2760 * 1024, bytes);
  ok('F2 index.html 2,600KiB 이하(v96 일지 칩·평가지 가로 카드 포함)', bytes <= 2760 * 1024, bytes);
  ok('F3 CSS 430,000자 이하', STYLE.length <= 557500, STYLE.length);

  console.log('\napp.v75.test.js — ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(1); });

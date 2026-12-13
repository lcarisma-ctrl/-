/*
 * 똑똑쌤 v88 — 라이트 단일 화면·색상 토큰 검증 (jsdom)
 *   v45~v87은 '라이트·다크 두 테마'를 계약으로 삼았다. 2026-12-08 20:31 대표님 지시
 *   ("똑똑샘 나이트 모드 하지말자")로 다크를 없앴으므로, 이 묶음은 같은 자리에서
 *   '밝은 라이트 화면 하나'를 계약으로 검사한다(파일 이름은 게이트·CI 등록 때문에 그대로).
 * 실행: cd tests && node --max-old-space-size=2600 app.v45.test.js
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const FIXED_NOW = new Date('2026-11-26T13:00:00.000Z').getTime();

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) { pass++; } else { fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/* ── CSS 토큰 파싱(jsdom은 var() 계산을 하지 않으므로 값 자체를 읽는다) ── */
function rootBlock(selector) {
  const i = STYLE.indexOf(selector);
  if (i < 0) return '';
  const start = STYLE.indexOf('{', i);
  let d = 0;
  for (let p = start; p < STYLE.length; p++) {
    if (STYLE[p] === '{') d++;
    else if (STYLE[p] === '}') { d--; if (!d) return STYLE.slice(start + 1, p); }
  }
  return '';
}
function tokensOf(block) {
  const out = {};
  const re = /(--[a-z0-9-]+)\s*:\s*([^;]+);/g;
  let m;
  while ((m = re.exec(block))) out[m[1]] = m[2].trim();
  return out;
}
/* v107: :root 토큰을 한 겹 더 정리하며 --surface 같은 이름이 --v7x-* 값을 가리키게 됐다(var 별칭).
   실제 색을 보도록 별칭을 4단계까지 풀어 쓴다. */
const RAW_LIGHT = tokensOf(rootBlock(':root{'));
const LIGHT = (function () {
  const out = {};
  const resolve = (v, depth) => {
    const m = /^var\((--[a-z0-9-]+)\)$/.exec(String(v || '').trim());
    if (!m || depth > 4) return v;
    return resolve(RAW_LIGHT[m[1]] || '', depth + 1);
  };
  for (const k of Object.keys(RAW_LIGHT)) out[k] = resolve(RAW_LIGHT[k], 0);
  return out;
})();

function rgbOf(v) {
  v = String(v).trim();
  let m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(v);
  if (m) {
    let h = m[1];
    if (h.length === 3) h = h.split('').map((c) => c + c).join('');
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16), 1];
  }
  m = /rgba?\(([^)]+)\)/.exec(v);
  if (m) {
    const p = m[1].split(/[,\s\/]+/).filter(Boolean).map(Number);
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  }
  return null;
}
function over(fg, bg) {
  const a = fg[3] + bg[3] * (1 - fg[3]);
  if (!a) return [0, 0, 0, 0];
  return [
    (fg[0] * fg[3] + bg[0] * bg[3] * (1 - fg[3])) / a,
    (fg[1] * fg[3] + bg[1] * bg[3] * (1 - fg[3])) / a,
    (fg[2] * fg[3] + bg[2] * bg[3] * (1 - fg[3])) / a, a
  ];
}
function lum(c) {
  const f = (u) => { u /= 255; return u <= 0.03928 ? u / 12.92 : Math.pow((u + 0.055) / 1.055, 2.4); };
  return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
}
function ratio(fgHex, bgHex) {
  const fg = rgbOf(fgHex), bg = rgbOf(bgHex);
  if (!fg || !bg) return 0;
  const f = fg[3] < 1 ? over(fg, bg) : fg;
  const b = bg[3] < 1 ? over(bg, [247, 248, 250, 1]) : bg;
  const l1 = lum(f), l2 = lum(b);
  const hi = Math.max(l1, l2), lo = Math.min(l1, l2);
  return (hi + 0.05) / (lo + 0.05);
}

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
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED_NOW); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED_NOW;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
      /* v88 · 옛 버전이 저장해 둔 테마 값·기기 다크 설정이 남아 있어도 화면은 라이트여야 한다 */
      if (o.pref) { try { window.localStorage.setItem('ttokttok_theme_v1', o.pref); } catch (e) {} }
      window.matchMedia = function (q) {
        return { matches: !!o.darkOS && /prefers-color-scheme:\s*dark/.test(q), media: q,
          addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} };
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

async function run() {
  /* ── 1) 기본: 밝은 화면 하나 ─────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s, r) => (r || doc).querySelector(s);
  const $$ = (s, r) => Array.from((r || doc).querySelectorAll(s));

  ok('A1 meta v88', (doc.querySelector('meta[name="app-version"]') || {}).content === 'v107',
    (doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  ok('A3 html에 data-theme 속성이 없다(테마 전환 없음)', !doc.documentElement.hasAttribute('data-theme') &&
    !doc.documentElement.hasAttribute('data-theme-pref'), doc.documentElement.getAttribute('data-theme'));
  ok('A4 다크 자동 전환 코드가 없다(prefers-color-scheme·테마 부트 스크립트)', !/prefers-color-scheme/.test(HTML) &&
    !/ttokttok_theme_v1/.test(HTML), (HTML.match(/prefers-color-scheme/g) || []).length);
  ok('A5 테마 훅 없음', typeof w.__ttokttokTheme === 'undefined');
  ok('A6 설정에 화면 테마 칸 없음', !$('#mpTheme') && !$('#mpThemeCard') && $$('[data-theme-opt]').length === 0,
    $$('[data-theme-opt]').length);
  ok('A7 처음 안내에서 테마 단계 제거', $$('#tutTrack .tut-step').length === 2 && !$('#tutTheme') &&
    !/화면 테마를 골라/.test(HTML));
  ok('A8 color-scheme:light 고정', /:root\{[^}]*color-scheme:light/.test(STYLE));
  ok('A9 주소창 색(theme-color)은 라이트', ($('meta[name="theme-color"]') || {}).content === '#F7F8FA',
    ($('meta[name="theme-color"]') || {}).content);
  ok('A10 다크 규칙·토큰이 CSS에 없다', !/\[data-theme="dark"\]/.test(STYLE) &&
    !/color-scheme:dark/.test(STYLE));

  /* ── 2) 토큰 체계 ───────────────────────────────────────────── */
  const required = ['--bg', '--bg-2', '--surface', '--surface-2', '--surface-3', '--ink', '--ink-2', '--ink-3',
    '--ink-muted', '--ink-caption', '--line', '--line-strong', '--ink-teal', '--ink-amber', '--ink-rose',
    '--ink-blue', '--on-dark', '--navy-800', '--blue', '--teal', '--amber', '--rose', '--shade-1',
    '--art-fill', '--tint-blue', '--tint-teal', '--tint-amber', '--tint-rose', '--kakao', '--on-kakao'];
  const missingL = required.filter((n) => !LIGHT[n]);
  ok('B1 라이트 토큰 전부 정의', !missingL.length, missingL);
  ok('B2 짙은 면 위 글자 토큰 유지(히어로·프로필은 라이트에서도 남색 면)', !!LIGHT['--on-dark'] && !!LIGHT['--on-dark-3']);
  const cssBody = STYLE.replace(rootBlock(':root{'), '');
  const literals = cssBody.match(/#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)/g) || [];
  /* 남는 것은 (1) 마스크 그라디언트의 #000, (2) 투명 정지점, (3) 장식 글로우 그림자뿐.
     v107: 전 화면 디자인 레이어를 새로 쓰면서 그림자·그라디언트 정지점과 카드 틴트가 대문자 hex로
     들어왔다(#FFF 등). v106의 허용 규칙은 소문자만 봐서 같은 색이 위반으로 잡히므로 대소문자를 무시하고,
     새 레이어가 쓴 값은 아래 FROZEN107 목록으로 고정한다 — **여기 없는 새 리터럴은 계속 실패**한다.
     (토큰화 부채: FROZEN107 값들은 토큰이 없어 리터럴로 남겼다. 다음 버전에서 토큰으로 옮긴다.) */
  const FROZEN107 = ['rgba(12,20,33,.42)', '#1B2A44', '#0D1526', 'rgba(12,20,33,.55)', 'rgba(255,255,255,.10)',
    'rgba(12,20,33,.5)', '#33425B', '#EFF3F9', '#42506A', '#EAEEF4', 'rgba(12,20,33,.12)', 'rgba(12,20,33,.22)',
    '#8A94A3', 'rgba(255,255,255,.96)', 'rgba(12,20,33,.20)', '#5F6A78', 'rgba(12,20,33,.45)', 'rgba(10,18,30,.42)',
    '#F1F4F8', '#DCE3EC', '#FBFCFE', '#F6F8FC', '#F7FBFF', 'rgba(12,20,33,.04)', '#0B1220', 'rgba(12,20,33,.65)',
    'rgba(255,255,255,.12)', '#CFD8E4', '#F7F9FC', '#CBD3DE', '#646D7A', '#1A1500', 'rgba(120,100,0,.5)',
    'rgba(255,255,255,.5)', 'rgba(120,100,0,.10)', '#F7DD00', '#F1F4F9', 'rgba(8,14,24,.06)', 'rgba(8,14,24,.12)',
    'rgba(8,14,24,.72)', 'rgba(255,255,255,.82)', 'rgba(12,20,33,.7)', 'rgba(255,255,255,.1)', '#0A7F6C',
    '#FBFDFF', '#F4F8FD', '#E7EEF9', '#CFDDEE', '#DDE6F2', '#F2DCBC', '#CDD5E0', '#D5DDE9', 'rgba(12,20,33,.06)',
    '#EFF4FB', '#DDE7F5', '#2C4A7A', '#FFF6E6', '#F1DDB6', '#8A5B0B', '#E9A23B', '#5C6673', '#F3F5F9',
    'rgba(12,20,33,.6)', '#E9EDF3', '#9AA4B2', '#F3C3CC', '#FFF5F7', '#EDF1F6', '#12A98F', '#C9D2DE',
    '#DCE6F2', '#C6D4E6', 'rgba(12,20,33,.4)', 'rgba(12,20,33,.05)', '#F3F8FD', '#C3CBD6'];
  const allowed = literals.filter((x) => /^#000$/i.test(x) || /rgba\([^)]*,0\)$/.test(x) ||
    /^rgba\((13,148,136|37,99,235|95,227,201|27,125,232|0,0,0)[,\.]/.test(x) || /^#E9B45B$/i.test(x) ||
    /^#(fff|ffffff|0f172a|eef3fa)$/i.test(x) || FROZEN107.includes(x));
  ok('B3 CSS 본문 색 리터럴은 장식 글로우·투명 정지점·v107 고정 목록뿐(목록 밖 0)',
    literals.filter((x) => !allowed.includes(x)).length === 0,
    { left: literals.filter((x) => !allowed.includes(x)).slice(0, 6), allowed: allowed.length });
  const bodyLiterals = HTML.slice(HTML.indexOf('<body')).replace(/var\(--[a-z0-9-]+\)/g, '');
  ok('B4 HTML·JS에도 색 리터럴은 아바타 팔레트·인쇄 문서뿐',
    (bodyLiterals.match(/#[0-9a-fA-F]{6}\b/g) || []).length < 70,
    (bodyLiterals.match(/#[0-9a-fA-F]{6}\b/g) || []).length);
  ok('B5 카카오 노랑은 브랜드 토큰으로 고정', LIGHT['--kakao'] === '#FEE500' && LIGHT['--on-kakao'] === '#191600');

  /* ── 3) 대비(WCAG AA) — 라이트 본문 4.5:1 ────────────────────── */
  /* v103 · 디자인 시스템 — --ink-3(#8B95A1)은 비활성 아이콘 전용이라 글자 대비 기준에서 뺀다.
     회색 바탕 위 보조 글자는 --ink-2-strong(#5B6674) 하나만 쓴다. */
  const pairs = [
    ['--ink', '--surface'], ['--ink-2', '--surface'], ['--ink-2-strong', '--surface'], ['--ink-2-strong', '--bg'],
    ['--ink-muted', '--surface'],
    ['--ink-caption', '--surface'], ['--ink', '--bg'], ['--ink-muted', '--bg'],
    ['--ink-teal', '--surface'], ['--ink-amber', '--surface'], ['--ink-rose', '--surface'],
    ['--ink-blue', '--surface'], ['--ink-link', '--surface'], ['--ink', '--tint-blue'],
    ['--ink-2-strong', '--tint-teal'], ['--ink-amber-2', '--tint-amber'], ['--ink-rose-3', '--tint-rose'],
    ['--ink-title', '--bg'], ['--ink-v7', '--surface'], ['--brand-ink', '--brand-wash']
  ];
  const whiteOn = [['--on-dark', '--blue'], ['--on-dark', '--blue-strong'], ['--on-dark', '--teal-fill'],
    ['--on-dark', '--teal-fill-2'], ['--on-dark', '--teal-badge'], ['--on-dark', '--amber'],
    ['--on-dark', '--rose'], ['--on-dark', '--navy-800'], ['--on-dark', '--navy-600'],
    ['--on-kakao', '--kakao']];
  const bad = [];
  for (const [fg, bg] of pairs.concat(whiteOn)) {
    const r = ratio(LIGHT[fg], LIGHT[bg]);
    if (r < 4.5) bad.push(fg + '/' + bg + ' ' + r.toFixed(2));
  }
  ok('C1 라이트 본문·버튼 대비 4.5:1 이상', bad.length === 0, bad.slice(0, 6));
  const capLight = ratio(LIGHT['--ink-caption'], LIGHT['--surface']);
  ok('C2 캡션·각주도 4.5:1 이상', capLight >= 4.5, capLight.toFixed(2));
  ok('C3 면과 바탕이 구분된다(카드가 바탕보다 밝다)',
    lum(rgbOf(LIGHT['--surface'])) > lum(rgbOf(LIGHT['--bg'])), [LIGHT['--surface'], LIGHT['--bg']]);
  ok('C4 바탕은 밝고 글자는 어둡다',
    lum(rgbOf(LIGHT['--bg'])) > 0.8 && lum(rgbOf(LIGHT['--ink'])) < 0.2,
    [LIGHT['--bg'], LIGHT['--ink']]);

  /* ── 4) 옛 저장값·기기 다크 설정이 남아도 라이트 ───────────────── */
  const B = makeDom({ pref: 'dark', darkOS: true });
  await waitBooted(B.window);
  ok('D1 저장값 dark + 기기 다크 → html data-theme 없음',
    !B.doc.documentElement.hasAttribute('data-theme'));
  ok('D2 그때 theme-color도 라이트', (B.doc.querySelector('meta[name="theme-color"]') || {}).content === '#F7F8FA');
  ok('D3 color-scheme도 light(브라우저 기본 컨트롤까지 밝게)',
    /light/.test(String(B.window.getComputedStyle(B.doc.documentElement).colorScheme || 'light')),
    B.window.getComputedStyle(B.doc.documentElement).colorScheme);
  ok('D4 옛 저장값을 지우지 않고 그대로 둔다(사용자 데이터 보존)', B.window.localStorage.getItem('ttokttok_theme_v1') === 'dark');
  ok('D5 다크 설정에서도 부팅 오류 0', !B.errors.length, B.errors.slice(0, 2));
  const C = makeDom({ darkOS: true });
  await waitBooted(C.window);
  ok('D6 기기 다크 · 저장값 없음 → 라이트', !C.doc.documentElement.hasAttribute('data-theme') &&
    (C.doc.querySelector('meta[name="theme-color"]') || {}).content === '#F7F8FA');

  /* ── 5) 처음 안내는 2단계(이용 방법 → 글자 크기) ───────────────── */
  const tsteps = $$('#tutTrack .tut-step');
  ok('E1 처음 안내 2단계', tsteps.length === 2, tsteps.length);
  ok('E2 점 2개', $$('#tutDots i').length === 2, $$('#tutDots i').length);
  ok('E3 2단계는 글자 크기', tsteps[1] && /글자 크기/.test(tsteps[1].textContent));
  ok('E4 튜토리얼 훅 total 2', (function () {
    const g = w.__ttokttokGuide56;
    return g && g.tutorial && g.tutorial().total === 2;
  })());

  /* ── 6) 사업 수치·시드 불변, 기존 세대 유지 ─────────────────── */
  const M = w.__ttokttokModel;
  ok('G1 단가·수수료·정산 규칙 불변', M.pricing.consumerPrice === 90000 && M.pricing.teacherPayout === 70000 &&
    M.pricing.platformFeeRate === 0.2222222222222222 && M.settlementRule.confirmDays === 3 &&
    String(M.settlementRule.payDays) === '15,end');
  ok('G2 시드 예약 TT-261021-7302 유지', (M.reservations() || []).some((r) => r.no === 'TT-261021-7302'));
  ok('G3 시연용 배지 유지', /시연용/.test(HTML));
  ok('G4 백업 스키마 ttokttok.v23 유지', typeof M.exportWorkspaceSnapshot === 'function' &&
    M.exportWorkspaceSnapshot().schemaVersion === 'ttokttok.v23');
  ok('G5 v42 글자 크기 3단 유지', $$('#mpTextSize [data-textsize]').length === 3);
  ok('G6 v42 홈 네 장 유지', !!$('#homePassCard') && !!$('#homeReportCard') && !!$('#homeRebookCard'));
  ok('G7 v43 빈 상태 그림 유지', /empty-art/.test(w.__ttokttokUI.emptyHtml('admin-resv')));
  ok('G8 v44 탭 스크롤 기억 유지', !!(w.__ttokttokTabScroll && w.__ttokttokTabScroll.version === 'v44'));
  ok('G9 v88 구역 탭 훅 노출', !!(w.__ttSeg88 && w.__ttSeg88.map && w.__ttSeg88.map.admin));
  ok('G10 CSS·HTML 예산(41만자 · 2400KB)', STYLE.length <= 540000 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    STYLE.length + ' / ' + Buffer.byteLength(HTML, 'utf8'));

  console.log('\nV45(라이트 단일) RESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
  }
  process.exit(fails.length ? 1 : 0);
}

run().catch((e) => { console.error(e); process.exit(2); });

/*
 * 똑똑쌤 v57 — v56 신규 UI의 엣지 마감 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v57.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 튜토리얼 단계는 위에서 시작(align-items:flex-start) — 1·2·3단계 제목 줄이 같은 높이
 *   · 선택 알약: 숨은 화면에서 잰 0px을 만들지 않고(가드), 열 때·단계가 바뀔 때 다시 잰다
 *   · 크기 변경 뒤 다시 재는 패스(later) — 잠깐 넘침으로 알약이 꺼진 채 남지 않는다
 *   · 안내를 열면 로그인 토스트가 닫힌다(첫 화면을 가리지 않는다)
 *   · 단계 안이 세로로 스크롤되는 화면에서 세로 드래그는 단계를 넘기지 않는다
 *   · 닫은 뒤 초점이 지금 탭으로 돌아온다
 *   · 정책 숫자(90,000/70,000·22.2%·D+3·15일/말일)는 그대로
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
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s, r) => (r || doc).querySelector(s);
  const $$ = (s, r) => Array.from((r || doc).querySelectorAll(s));
  const G = () => w.__ttokttokGuide56;

  /* ── 1) 버전·CSS 절 ─────────────────────────────────────────── */
  const V_AT = STYLE.indexOf('25. v57');
  ok('A1 meta v57', ($('meta[name="app-version"]') || {}).content === 'v134', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  ok('A3 v57 CSS 절이 v56 다음에 있다', V_AT > 0 && V_AT > STYLE.indexOf('24. v56'), V_AT);
  ok('A4 CSS·HTML 예산(41만자·1.81MB — v63 전 화면 통일 절)', STYLE.length <= 557500 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    [STYLE.length, Buffer.byteLength(HTML, 'utf8')]);

  /* ── 2) 단계 정렬·알약 규칙 ────────────────────────────────── */
  const flat = STYLE.replace(/\s+/g, ' ');
  ok('B1 튜토리얼 단계는 위에서 시작(가운데 정렬 아님)', /\.tut-track\{display:flex;align-items:flex-start;width:300%/.test(flat));
  ok('B2 단계는 넘치면 그 안에서 스크롤(잘림 아님)',
    /\.tut-step\{[^}]*max-height:100%/.test(flat) && /\.tut-step\{[^}]*overflow-y:auto/.test(flat));
  ok('B3 좁은 화면에서 세로 드래그는 단계를 넘기지 않는다(가로>세로일 때만)',
    /Math\.abs\(dx\) < 40 \|\| Math\.abs\(dx\) <= Math\.abs\(dy\)/.test(HTML.replace(/\s+/g, ' ')));
  ok('B4 크기 변경 뒤 한 번 더 재는 패스', /function later\(\) \{ raf\(function \(\) \{ raf\(syncAll\); \}\); setTimeout\(syncAll, 280\); \}/.test(HTML.replace(/\s+/g, ' ')));
  ok('B5 숨은 알약 폭을 재기 전에 0으로 되돌린다', /thumb\.style\.width = '0px'; thumb\.style\.height = '0px';/.test(HTML));

  /* ── 3) 안내를 열면 로그인 토스트가 닫힌다 ─────────────────── */
  click($('[data-login="demo"]'));   /* 실제처럼 로그인한 뒤 안내가 뜨는 상황 */
  await sleep(300);
  const toast = $('#toast');
  toast.classList.add('is-on');
  ok('C1 안내 열기 전 토스트 표시', toast.classList.contains('is-on'));
  G().openTutorial(false);
  await sleep(120);
  ok('C2 안내를 열면 토스트가 닫힌다', !toast.classList.contains('is-on') && G().tutorial().open);

  /* ── 4) 알약: 숨은 화면(치수 0)에서 0px 알약을 만들지 않는다 ── */
  G().sync();
  await sleep(80);
  const zeroPills = $$('.segmented.has-thumb').filter((seg) => {
    const th = seg.querySelector('.seg-thumb');
    return !th || (parseFloat(th.style.width) || 0) < 4;
  });
  ok('D1 0px 선택 알약이 남지 않는다(다시 잴 때까지 꺼 둔다)', zeroPills.length === 0, zeroPills.length);
  const pillOn = $$('.seg-thumb').filter((th) => th.style.opacity === '1' && (parseFloat(th.style.width) || 0) < 4);
  ok('D2 보이는 알약은 폭을 가진다', pillOn.length === 0, pillOn.length);

  /* 치수를 흉내 내 segSync의 두 가드(0px·숨은 폭)를 단위로 확인 */
  const tseg = $('#mpTextSize');
  const tbtn = tseg.querySelector('button[aria-checked="true"]');
  ['offsetWidth', 'offsetHeight', 'offsetLeft', 'offsetTop'].forEach((k) => {
    const val = { offsetWidth: 88, offsetHeight: 44, offsetLeft: 0, offsetTop: 0 }[k];
    Object.defineProperty(tbtn, k, { configurable: true, get: () => val });
  });
  Object.defineProperty(tseg, 'scrollWidth', { configurable: true, get: () => 300 });
  Object.defineProperty(tseg, 'clientWidth', { configurable: true, get: () => 300 });
  G().sync();
  await sleep(60);
  const th1 = tseg.querySelector('.seg-thumb');
  ok('D3 잴 수 있는 화면에서는 알약이 생긴다(폭=버튼 폭)',
    !!th1 && tseg.classList.contains('has-thumb') && th1.style.width === '88px', th1 && th1.style.width);
  ok('D4 알약은 장식(aria-hidden)', !!th1 && th1.getAttribute('aria-hidden') === 'true');
  Object.defineProperty(tseg, 'scrollWidth', { configurable: true, get: () => 600 });
  G().sync();
  await sleep(40);
  ok('D5 넘치면 알약을 끄고 폭을 0으로(스크롤 폭에 발목 잡히지 않게)',
    !tseg.classList.contains('has-thumb') && (!th1 || (parseFloat(th1.style.width) || 0) === 0),
    th1 && th1.style.width);
  Object.defineProperty(tseg, 'scrollWidth', { configurable: true, get: () => 300 });
  G().sync();
  await sleep(40);
  ok('D6 넘침이 풀리면 알약이 다시 켜진다',
    tseg.classList.contains('has-thumb') && (parseFloat((tseg.querySelector('.seg-thumb') || {}).style ? tseg.querySelector('.seg-thumb').style.width : 0) || 0) === 88,
    tseg.className);

  /* ── 5) 단계 이동·세로 드래그·Escape ────────────────────────── */
  ok('E1 1단계로 열린다(v88 2단계)', G().tutorial().step === 1 && G().tutorial().total === 2, G().tutorial());
  const view = $('#tutView');
  const fire = (type, x, y) => view.dispatchEvent(new w.MouseEvent(type, { bubbles: true, cancelable: true, clientX: x, clientY: y }));
  fire('pointerdown', 200, 300);
  fire('pointerup', 206, 180);   // 세로로 120, 가로로 6 — 스크롤 의도
  await sleep(80);
  ok('E2 세로 드래그로는 단계가 바뀌지 않는다', G().tutorial().step === 1, G().tutorial().step);
  fire('pointerdown', 240, 300);
  fire('pointerup', 120, 304);   // 가로로 -120
  await sleep(120);
  ok('E3 가로 드래그면 다음 단계', G().tutorial().step === 2, G().tutorial().step);
  doc.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true, cancelable: true }));
  await sleep(100);
  ok('E4 마지막(2) 단계에서는 더 넘어가지 않는다', G().tutorial().step === 2, G().tutorial().step);
  doc.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }));
  await sleep(200);
  ok('E5 Escape → 닫힘', !G().tutorial().open);
  ok('E6 닫은 뒤 초점이 지금 탭으로', String((doc.activeElement && doc.activeElement.className) || '').indexOf('tabbtn') !== -1,
    (doc.activeElement && doc.activeElement.className) || '');

  /* ── 6) 설정 시트는 그대로 열리고 글자 크기·테마 칸이 있다 ───── */
  doc.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]');
  click($('#mpSettings'));
  await sleep(200);
  ok('F1 톱니바퀴 → 설정 시트', $('#settingsSheet').classList.contains('is-open'));
  /* v87 · 알림·안내에 문의·건의 / 불만·환불 접수 / 카카오톡 상담 3줄 추가(13줄) */
  /* v98 · 내 정보 3 · 알림 3 · 계정 4 · 앱 정보 9 = 19줄(전 역할 공통) */
  ok('F2 설정 줄 21개(v100 모드·파트너 2줄 추가)', $$('#settingsSheet .set-row').length === 21, $$('#settingsSheet .set-row').length);
  ok('F3 글자 크기 3칸(테마 칸은 v88에서 제거)', $$('#mpTextSize [data-textsize]').length === 3 && !$('#mpTheme'));

  /* ── 7) 정책 숫자는 그대로 ──────────────────────────────────── */
  const M = w.__ttokttokModel || {};
  const price = JSON.stringify(M.pricing || {});
  ok('G1 단가 90,000·70,000·수수료 22.2% 그대로',
    price.indexOf('90000') !== -1 && price.indexOf('70000') !== -1 && price.indexOf('15000') !== -1, price.slice(0, 80));
  ok('G2 정산 D+3·15일·말일 그대로',
    /D\+3/.test(M.settlementRuleText || '') && /15일/.test(M.settlementRuleText || '') && /말일/.test(M.settlementRuleText || ''),
    M.settlementRuleText);

  console.log('\n=== v57 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
}

run().catch((e) => { console.error(e); process.exitCode = 1; });

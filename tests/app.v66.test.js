#!/usr/bin/env node
/*
 * 똑똑쌤 v66 — 인증번호 6칸 입력 UX · 로그인 극한 뷰포트 · 좁은 화면 디테일 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v66.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 6칸은 격자가 폭을 정한다 — 320px에서도 여섯 칸이 한 줄에 들어간다(v65까지 터치 규칙의
 *     인라인 min-width:44px 때문에 여섯 번째 칸이 화면 밖으로 잘렸다)
 *   · 한 자리를 넣으면 다음 칸으로, 빈 칸에서 Backspace를 누르면 앞 칸으로 가서 그 값을 지운다
 *   · 붙여넣기·문자 자동 채움으로 6자리가 한번에 들어오면 칸마다 나눠 담고 버튼이 살아난다
 *   · 6자리가 다 차면 칸 테두리가 확인색이 되고 화면읽기에도 알린다(is-complete · suCodeState)
 *   · 로그인 화면의 토스트는 body.toast-on으로 본문 자리를 비켜 간다(가로 화면은 띠를 따로 둔다)
 *   · 첫 화면은 글자 '아주 크게'에서도 사진 높이를 줄여 한 판에 들어간다
 *   · 단가·수수료·정산·시드 예약은 그대로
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

async function run() {
  /* ── 1) 버전·부팅·정책 ─────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s) => doc.querySelector(s);
  ok('A1 meta v66', ($('meta[name="app-version"]') || {}).content === 'v153', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  ok('A3 단가 90,000 · 선생님 70,000 · 수수료 22.2% 그대로',
    w.__ttokttokModel && w.__ttokttokModel.pricing.consumerPrice === 90000 &&
    w.__ttokttokModel.pricing.teacherPayout === 70000 &&
    Math.abs(w.__ttokttokModel.pricing.platformFeeRate - 0.2222222222222222) < 0.0001, w.__ttokttokModel && w.__ttokttokModel.pricing);
  ok('A4 정산 D+3 · 15일/말일 그대로',
    w.__ttokttokModel && w.__ttokttokModel.settlementRule.confirmDays === 3 &&
    String(w.__ttokttokModel.settlementRule.payDays) === '15,end');
  ok('A5 시드 예약 TT-261021-7302 그대로', /TT-261021-7302/.test(HTML));

  /* ── 2) CSS 계약 ─────────────────────────────────────────── */
  ok('B1 6칸은 6열 격자(최대 386px·가운데)',
    /#gateSheet\.auth64 \.su-code\{display:grid;grid-template-columns:repeat\(6,minmax\(0,1fr\)\)/.test(STYLE) &&
    /#gateSheet\.auth64 \.su-code\{[^}]*max-width:386px/.test(STYLE));
  ok('B2 칸은 min-width:0으로 줄어든다(인라인 44px를 이기는 격자)',
    /#gateSheet\.auth64 \.su-code input\{[^}]*min-width:0/.test(STYLE));
  ok('B3 채워진 칸·완성 상태의 시각 피드백', /\.su-code input\.is-filled\{/.test(STYLE) &&
    /\.su-code\.is-complete input\{/.test(STYLE) && /ttOtpPop/.test(STYLE));
  ok('B4 320에서는 칸 간격을 6px로', /@media\(max-width:379px\)\{[\s\S]{0,120}#gateSheet\.auth64 \.su-code\{gap:6px\}/.test(STYLE));
  ok('B5 토스트가 떠 있는 동안 본문 아래를 비운다(body.toast-on)',
    /body\.auth64-open\.toast-on #gateSheet\.auth64 \.auth64-body\{\s*padding-bottom:calc\(76px/.test(STYLE));
  ok('B6 가로·짧은 화면: 머리말 아래 띠에 토스트, 본문이 그만큼 내려간다',
    /@media\(orientation:landscape\) and \(max-height:520px\)\{[\s\S]{0,2400}body\.auth64-open \.toast\{top:calc\(env\(safe-area-inset-top\) \+ 52px\)!important/.test(STYLE) &&
    /body\.auth64-open\.toast-on #gateSheet\.auth64 \.auth64-body\{padding-top:44px\}/.test(STYLE));
  ok('B7 가로 화면은 여백을 줄여 주 버튼이 화면 안에(46px 리듬)',
    /@media\(orientation:landscape\) and \(max-height:520px\)\{[\s\S]{0,2400}#gateSheet\.auth64 \.su-cta,#gateSheet\.auth64 \.su-consent-head\{min-height:46px\}/.test(STYLE) &&
    /#gateSheet\.auth64 \.su-cta\{margin-top:10px\}/.test(STYLE));
  /* v75: v68 개편으로 사진 히어로(.hero64)가 사라져 이 규칙은 화면에 닿지 않았다(querySelectorAll 0).
     v75가 죽은 규칙을 지웠으므로 계약을 '다시 들어오지 않는다'로. */
  ok('B8 사진 히어로(.hero64) 높이 규칙은 v68 개편 뒤 죽은 규칙이라 지웠다',
    !/html\[data-textsize="xl"\] \.hero64\{height:calc\(clamp\(178px/.test(STYLE));
  ok('B9 560~719px 로그인 본문은 460px', /@media\(min-width:560px\) and \(max-width:719px\)\{[\s\S]{0,160}max-width:460px/.test(STYLE));
  ok('B10 320 + 아주 크게: 위치 안내가 카드 폭을 쓰고 버튼은 아래 줄',
    /html\[data-textsize="xl"\] \.gps-bar\{flex-wrap:wrap/.test(STYLE) &&
    /html\[data-textsize="xl"\] \.gps-bar \.btn\{flex:1 1 100%/.test(STYLE));
  ok('B11 좁은 화면에서 조용한 링크의 점은 감춘다', /\.gate64 \.q-dot\{display:none\}/.test(STYLE));
  ok('B12 터치 규칙은 6칸에 min-width를 걸지 않는다(높이만 44px)',
    /el\.closest\('\.su-code'\)\) \{ el\.style\.minHeight = TOUCH_MIN \+ 'px'; return; \}/.test(HTML));

  /* ── 3) 문구 — 좁은 화면에서 잘리지 않는 길이 ────────────────── */
  ok('C1 검색 안내는 짧게(지역·증상·이름 검색 · v147)', /placeholder="지역·증상·이름 검색"/.test(HTML));
  ok('C2 시·도 고르는 칸의 안내는 짧게(옵션 문구가 잘리지 않게)',
    !/<option[^>]*>시·도를 먼저 선택해 주세요/.test(HTML) && /<option value="">시·도를 먼저 선택<\/option>/.test(HTML));
  ok('C3 6칸은 숫자 키패드·한 자리·다음 칸 힌트',
    (HTML.match(/inputmode="numeric" maxlength="1"/g) || []).length === 6 &&
    /enterkeyhint="done" spellcheck="false" data-su-digit="6"/.test(HTML));
  ok('C4 화면읽기 알림 줄(suCodeState)이 있다', /id="suCodeState" aria-live="polite"/.test(HTML));

  /* ── 4) 6칸 입력 동작 ─────────────────────────────────────── */
  const box = $('#suCodeBox');
  const cells = Array.from(doc.querySelectorAll('#signupFlow [data-su-digit]'));
  ok('D1 칸 6개', cells.length === 6, cells.length);
  ok('D2 터치 규칙이 인라인 min-width를 걸지 않았다', cells.every((c) => !c.style.minWidth || c.style.minWidth === '0px'),
    cells.map((c) => c.style.minWidth));
  ok('D3 격자 상태 훅(v66)', !!w.__ttokttokOtp66 && w.__ttokttokOtp66.version === 'v66');
  const Otp = w.__ttokttokOtp66;
  const fire = (el, type, init) => el.dispatchEvent(new w.Event(type, Object.assign({ bubbles: true, cancelable: true }, init || {})));
  const key = (el, k) => el.dispatchEvent(new w.KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));
  const typeOne = (i, ch) => { const c = cells[i]; c.value = ch; fire(c, 'input'); };

  typeOne(0, '1');
  let st = Otp.state();
  ok('D4 한 자리를 넣으면 값이 남고 다음 칸으로 간다', st.value === '1' && st.filled === 1, st);
  ok('D5 다음 칸에 초점', doc.activeElement === cells[1], doc.activeElement && doc.activeElement.getAttribute && doc.activeElement.getAttribute('data-su-digit'));
  typeOne(1, '2');
  st = Otp.state();
  ok('D6 두 자리까지 채워지고 아직 버튼은 잠김', st.value === '12' && st.verifyDisabled === true && st.partial === true, st);
  /* 빈 칸에서 Backspace → 앞 칸으로 가서 그 값을 지운다 */
  cells[2].value = '';
  doc.activeElement && doc.activeElement.blur && doc.activeElement.blur();
  key(cells[2], 'Backspace');
  st = Otp.state();
  ok('D7 빈 칸 Backspace는 앞 칸 값을 지운다', st.value === '1' && st.filled === 1, st);
  ok('D8 그때 초점은 앞 칸(2번째)', doc.activeElement === cells[1], doc.activeElement && doc.activeElement.getAttribute && doc.activeElement.getAttribute('data-su-digit'));
  /* 붙여넣기 — 6자리를 한번에 */
  const ev = new w.Event('paste', { bubbles: true, cancelable: true });
  ev.clipboardData = { getData: () => '65 43-21' };
  cells[3].dispatchEvent(ev);
  st = Otp.state();
  ok('D9 붙여넣기 6자리를 칸마다 나눠 담는다', st.value === '654321', st);
  ok('D10 6자리가 차면 버튼이 살아난다', st.verifyDisabled === false, st);
  ok('D11 완성 표시(is-complete)와 화면읽기 안내', st.complete === true &&
    /6자리를 다 넣었어요/.test(($('#suCodeState') || {}).textContent || ''), st);
  ok('D12 완성되면 칸 모두 is-filled', st.filled === 6);
  /* 방향키·Delete */
  key(cells[5], 'ArrowLeft');
  ok('D13 왼쪽 화살표로 앞 칸', doc.activeElement === cells[4]);
  key(cells[4], 'Delete');
  st = Otp.state();
  ok('D14 Delete는 그 칸을 비우고 버튼을 잠근다', st.value === '65431' && st.filled === 5 && st.verifyDisabled === true, st);
  ok('D15 한 칸이 비면 완성 표시가 풀린다', st.complete === false && st.partial === true);
  /* 숫자가 아닌 글자는 버린다 */
  cells[4].value = 'a';
  fire(cells[4], 'input');
  st = Otp.state();
  ok('D16 숫자가 아닌 글자는 남지 않는다', st.value === '65431', st);
  /* 초기화 */
  click($('#suBack'));
  await sleep(120);
  st = Otp.state();
  ok('D17 로그인을 닫으면 칸과 표시가 초기화된다', st.value === '' && st.filled === 0 && st.complete === false &&
    !$('#suCodeBox').classList.contains('is-partial'), st);

  /* ── 5) 토스트 body 상태 ──────────────────────────────────── */
  click($('#gateSignupLink'));
  await sleep(160);
  ok('E1 로그인 전체 화면이면 body.auth64-open', doc.body.classList.contains('auth64-open'));
  w.eval && null;
  try { w.__ttokttokToast66 = null; } catch (e) {}
  /* toast()는 내부 함수 — 버튼으로 간접 확인하기 어려우므로 소스 계약을 본다 */
  ok('E2 toast()가 body.toast-on을 켜고 2.6초 뒤 끈다',
    /document\.body\.classList\.add\('toast-on'\)/.test(HTML) &&
    /toastEl\.classList\.remove\('is-on'\); toastEl\.classList\.remove\('is-ok'\);\s*try \{ document\.body\.classList\.remove\('toast-on'\)/.test(HTML));

  /* ── 6) 첫 화면 문구·구조 유지 ─────────────────────────────── */
  /* v68 — 전화 버튼은 첫 화면에서 내 정보 > 고객센터로 옮겼다(#gateCall은 그대로 존재). */
  ok('F1 첫 화면 시작·로그인·지역 + 전화 상담은 고객센터', !!$('#gateCta') && !!$('#gateSignupLink') &&
    !!$('#gateRegionBtn') && !!$('#gateCall') && !!$('#gateCall').closest('.cs-center'));
  ok('F2 첫 화면 카피(집으로 찾아오는 · 나만의 재활 선생님)', /오늘도 집에서/.test(HTML) &&
    /건강하게/.test(HTML) && /면허를 확인한 선생님이 우리 집에서 <span class="nw">1:1 · 방문 60분<\/span>/.test(HTML));  /* v71 · 구분점이 줄 끝에 매달리지 않게 한 덩어리 */
  ok('F3 수수료·정산 표기 유지', /고정 15,000원/.test(HTML) && /D\+3/.test(HTML));

  console.log((fails.length ? '✗ ' : '') + 'RESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(1); });

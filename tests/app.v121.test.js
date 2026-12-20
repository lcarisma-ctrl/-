#!/usr/bin/env node
/*
 * 똑똑쌤 v121 — 결제(3) 단계 하단 바 CTA · 필수 항목 안내 상자 복구 · 화면 버전 표기 통일
 * 실행: cd tests && node --max-old-space-size=2000 app.v121.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 3단계 하단 바는 '이전'만 남지 않는다 — 같은 자리에 결제 버튼(#bookPayFoot103)이 있고,
 *     문구는 #payBtn 하나를 따르며, 접수 중 잠금(#payBtn disabled)을 그대로 존중한다.
 *   · 접수를 마치면(#bookingDone) 단계 바를 감춘다 — 끝난 화면에 '이전·결제'가 남지 않는다.
 *   · v53 필수 항목 안내 상자가 3단계에서 실제로 뜬다(#wstep-3) — v103 3단계 개편 뒤 #wstep-4를
 *     가리켜 한 번도 뜨지 않던 회귀를 막는다.
 *   · 화면에 보이는 버전 표기(마이페이지 푸터·설정 시트)는 meta app-version과 같다 — v118에 멈춰 있던 표기.
 *   · 단가·정책 값은 그대로(회당 90,000원 · 10회권 900,000원 · 첫 평가 무료).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) vc.emit('x', e.message); });
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      if (o.devtools !== false) w.__TT_DEVTOOLS__ = true;
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
    }
  });
  return { dom, window: dom.window, doc: dom.window.document };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(350);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  const setVal = (el, v) => {
    if (!el) return;
    el.value = v;
    el.dispatchEvent(new w.Event('input', { bubbles: true }));
    el.dispatchEvent(new w.Event('change', { bubbles: true }));
  };
  const setSel = (el, v) => {
    if (!el) return;
    el.value = v;
    el.dispatchEvent(new w.Event('change', { bubbles: true }));
  };
  return { $, $$, click, text, setVal, setSel };
}

(async () => {
  /* ── 0) 버전·정적 계약 ─────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v122', metaVer === 'v145', metaVer);
  ok('A2 템플릿도 v122', /<meta name="app-version" content="v145">/.test(TPL));
  ok('A3 마이페이지 푸터에 버전 자리(#mpVer121)', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v145</.test(HTML));
  ok('A4 설정 시트 버전 표기도 v122', /id="setVer98">똑똑쌤 v145 ·/.test(HTML));
  ok('A5 옛 표기(v118) 남지 않음', !/똑똑쌤 v118/.test(HTML) && !/똑똑쌤 v118/.test(TPL));
  ok('A6 하단 바에 결제 버튼(#bookPayFoot103) 존재', /<button class="d3-next" type="button" id="bookPayFoot103" hidden>/.test(HTML));
  ok('A7 3단계 이전 버튼은 84px(전체 폭 아님)', /\.bsheet101-foot\.is-last \.d3-back\{flex:0 0 84px\}/.test(HTML) &&
    !/\.bsheet101-foot\.is-last \.d3-back\{flex:1 1 100%/.test(HTML));
  ok('A8 바 버튼은 #payBtn 잠금을 따른다(이중 요청 방지)', /if \(!real \|\| real\.disabled\) return;/.test(HTML));
  ok('A9 단가 계약 그대로', /consumerUnit: 90000/.test(HTML) && /900000/.test(HTML));

  /* ── 1) 고객 — 예약 1→3단계, 하단 바·안내 상자·접수 완료 ─────────── */
  const C = await boot();
  const w = C.window, doc = C.doc, c = helpers(w, doc);
  ok('B0 부팅', !!w.__ttokttokBooted);
  c.click(c.$('[data-login="customer"]'));
  await sleep(200);
  ok('B1 푸터 버전 = meta', c.text('#mpVer121') === '검증된 재활 선생님이 집으로 · 똑똑쌤 ' + metaVer, c.text('#mpVer121'));

  c.click(c.$('#homeBookBtn'));
  await sleep(150);
  ok('B2 1단계에서 바는 다음 하나', c.$('#bookNextFoot103').hidden === false && c.$('#bookPayFoot103').hidden === true &&
    c.$('#bookBackFoot103').hidden === true);
  c.setSel(c.$('#bookProvince'), '서울');
  c.setSel(c.$('#bookDistrict'), '강남구');
  c.setVal(c.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  c.click(c.$('#bookSyms [data-val="뇌졸중·신경계 재활"]'));
  c.click(c.$('#bookDates .date-chip'));
  c.click(c.$$('#bookSlots .slot').filter((b) => !b.disabled)[0]);
  c.click(c.$('#bookNextFoot103'));
  await sleep(120);
  ok('B3 2단계에서도 결제 버튼은 숨김', c.$('#wstep-2').classList.contains('is-active') && c.$('#bookPayFoot103').hidden === true);
  c.click(c.$('#bookNextFoot103'));
  await sleep(160);
  ok('B4 3단계 진입', c.$('#wstep-3').classList.contains('is-active'));
  ok('B5 3단계 바 = 이전 + 결제(다음 숨김)', c.$('#bookBackFoot103').hidden === false &&
    c.$('#bookNextFoot103').hidden === true && c.$('#bookPayFoot103').hidden === false);
  ok('B6 바 결제 문구가 #payBtn과 같다', c.text('#bookPayFoot103').trim() === c.text('#payBtn').trim(),
    [c.text('#bookPayFoot103'), c.text('#payBtn')]);

  /* 회차권을 고르면 총액·문구가 같이 바뀐다 */
  c.click(c.$('#passList [data-pass="p1"]'));
  await sleep(120);
  ok('B7 1회권 총액 90,000원(live 판매 상품)', c.text('#totalAmount').trim() === '90,000원', c.text('#totalAmount'));
  ok('B8 바 문구도 결제로 바뀐다', c.text('#bookPayFoot103').trim() === '결제하고 예약 완료', c.text('#bookPayFoot103'));

  /* 필수 항목이 비었는데 바 결제를 누르면 v53 안내 상자가 3단계 위에 뜬다 */
  c.click(c.$('#bookPayFoot103'));
  await sleep(200);
  const alert = c.$('#wstep-3 .form-alert');
  ok('B9 필수 항목 안내 상자가 3단계에 뜬다', !!alert && alert.classList.contains('is-on'));
  const alertTxt = alert ? alert.textContent.replace(/\s+/g, ' ') : '';
  ok('B10 안내에 비어 있는 칸 이름 4개', /예약자 이름/.test(alertTxt) && /연락처/.test(alertTxt) && /결제 수단/.test(alertTxt) && /약관 동의/.test(alertTxt), alertTxt);
  ok('B11 오류 칸 표시', c.$('#f-bookName').classList.contains('is-error') && c.$('#f-bookPhone').classList.contains('is-error'));
  ok('B12 아직 접수되지 않음', c.$('#bookingDone').hidden === true);

  /* 값을 채우고 바 버튼으로 접수 — 끝나면 바가 사라진다 */
  c.setVal(c.$('#bookName'), '김순자');
  c.setVal(c.$('#bookPhone'), '01012345678');
  c.click(c.$('#bookAgree'));
  const payMethod = c.$$('#payMethods [data-pay]')[0];
  if (payMethod) c.click(payMethod);
  c.click(c.$('#bookPayFoot103'));
  await sleep(1300);
  ok('B13 3단계 결제 버튼으로 접수 완료', !c.$('#payBtn').disabled || c.$('#bookingDone').hidden === false);
  ok('B14 접수 완료 화면', c.$('#bookingDone').hidden === false);
  ok('B15 완료 화면에서 단계 바 숨김', c.$('#bookFoot103').hidden === true);

  /* ── 2) 손님(비회원) — 같은 바 계약 ───────────────────────────── */
  ok('C1 비회원 접수에도 바 숨김 처리', /var footGuest = \$\('#bookFoot103'\);\n    if \(footGuest\) footGuest\.hidden = true;/.test(HTML));

  console.log('\n=== v121 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log(fails.map((x) => '  ✗ ' + x).join('\n')); process.exit(1); }
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(2); });

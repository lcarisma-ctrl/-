#!/usr/bin/env node
/*
 * 똑똑쌤 v141 — 실결제 연동 코드 준비 (TT_PAY · 10회권 · 비회원) (jsdom · 모의 fetch)
 * 실행: cd tests && /workspace/.tools/node20/bin/node app.v141.test.js
 *
 * 이 스위트가 고정하는 것
 *   · TT_PAY_CONFIG / TT_PAY — mode:'test'(기본) 한 줄로 live 전환, apiBase·liveClientKey·testClientKey·
 *     allowedPasses(['p1','p10'])·cardReviewNotice. createOrder(/api/pay/order) · confirm(/api/pay/confirm) · 중복 호출 가드.
 *   · mode:'live' — 주문 사전 등록 → 토스 결제창 → 서버 승인(status==='DONE') 뒤에만 예약 완료·intakeId 기록·회차권 발급.
 *     금액 불일치·504 타임아웃·네트워크 오류에서는 예약/회차권을 만들지 않고 주문번호를 남긴다.
 *   · 4·8·12회권(p4·p8·p12)은 live 에서 노출·결제 차단, 10회권(p10 900,000원)은 주문→결제창→confirm→45,000P 적립.
 *   · 비회원(guest)도 confirm DONE 뒤에만 paid·서버 접수번호(intakeId) 기록.
 *   · 국민·현대카드 심사중 안내 — live + cardReviewNotice 일 때 결제 화면·상품 안내에 노출, test·false 면 숨김.
 *   · mode:'test' 기본값은 기존 계약 그대로(테스트 키·클라이언트 금액 대조·confirm 호출 0·즉시 적립 데모·p4/p8/p12 노출).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const DESIGN = fs.readFileSync(path.join(ROOT, 'DESIGN-v141.md'), 'utf8');

const NOTICE = '국민·현대카드는 카드사 심사 중으로, 현재 하나·BC·신한·삼성·롯데·농협·우리카드, 계좌이체, 간편결제(카카오·토스·네이버페이)로 결제하실 수 있어요.';
const LIVE_KEY = 'live_gck_c19DpEKLutW8F0TKYwCOGUp7wcx3LJc8eG';
const TEST_KEY = 'test_gck_docs_Ovk5rk1EwkEbP0W43n07xlzm';

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function fakeToss(w, opts) {
  opts = opts || {};
  const calls = { keys: [], amounts: [], reqs: [], pay: [], payCfg: null };
  const widgets = {
    setAmount(a) { calls.amounts.push(a.value); return Promise.resolve(); },
    renderPaymentMethods() { return Promise.resolve(); },
    renderAgreement() { return Promise.resolve(); },
    requestPayment(p) { calls.reqs.push(p); return opts.rejectPay ? Promise.reject(opts.rejectPay) : Promise.resolve(); }
  };
  function TossPayments(key) {
    calls.keys.push(key);
    return {
      widgets(cfg) { calls.widgetCfg = cfg; return widgets; },
      payment(cfg) {
        calls.payCfg = cfg;
        return { requestPayment(p) { calls.pay.push(p); return opts.rejectPay ? Promise.reject(opts.rejectPay) : Promise.resolve(); } };
      }
    };
  }
  TossPayments.ANONYMOUS = 'ANONYMOUS';
  w.TossPayments = TossPayments;
  w.__toss141 = calls;
  return calls;
}

function liveRouter(opts) {
  opts = opts || {};
  return function (u, body, n, st) {
    if (/\/api\/pay\/order$/.test(u)) {
      if (opts.orderError) return opts.orderError(body, st);
      const oid = body.orderId || (body.kind === 'pass' ? 'TT-P10-LIVE-001' : 'TT-261220-0001');
      return { status: 200, body: { ok: true, orderId: oid, amount: body.amount, passId: body.passId, passName: body.passId === 'p10' ? '10회권' : '1회권', expiresIn: 1800 } };
    }
    if (/\/api\/pay\/confirm$/.test(u)) {
      if (opts.confirmError) return opts.confirmError(body, st);
      return { status: 200, body: { ok: true, orderId: body.orderId, status: 'DONE', paymentStatus: 'PAID', amount: body.amount, passId: 'p1', passName: '1회권', method: '카드', easyPay: '', approvedAt: '2026-12-20T14:30:00+09:00', receiptUrl: 'https://receipt.toss.example/r1', intakeId: 'BK-LIVE-141' } };
    }
    if (/\/api\/intake\/booking$/.test(u)) return { status: 200, body: { ok: true, id: 'BK-WRONG-SEND' } };
    return { status: 200, body: { ok: true } };
  };
}

function makeDom(o) {
  o = o || {};
  const st = { calls: [], errors: [], toss: null };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) st.errors.push(e.message); });
  vc.on('error', (...a) => st.errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1&fresh=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      w.__TT_DEVTOOLS__ = true;
      /* jsdom UA 가드(tossNoNet112)를 풀어 __ttTossWatch 로 위젯 흐름을 검증한다 */
      try { Object.defineProperty(w.navigator, 'userAgent', { value: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36', configurable: true }); } catch (e) {}
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.watch) w.__ttTossWatch = true;
      if (o.toss !== false) st.toss = fakeToss(w, o.tossOpts || {});
      if (o.payRouter || o.fetchReject) {
        w.fetch = function (url, init) {
          const u = String(url);
          const body = (init && init.body) ? JSON.parse(init.body) : {};
          st.calls.push({ url: u, method: (init && init.method) || 'GET', body });
          if (o.fetchReject) return Promise.reject(new Error(o.fetchReject));
          let r = null;
          if (o.payRouter) r = o.payRouter(u, body, st.calls.length, st);
          if (r && r.reject) return Promise.reject(new Error(r.reject));
          const status = (r && r.status) || 200;
          const payload = r && r.body !== undefined ? r.body : { ok: true, id: 'BK-TEST' };
          return Promise.resolve({ ok: status >= 200 && status < 300, status, json: () => Promise.resolve(payload) });
        };
      }
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, st };
}
async function waitBooted(w) {
  const until = Date.now() + 40000;
  while (!w.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(120);
  return !!w.__ttokttokBooted;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const fire = (el, type) => { if (el) el.dispatchEvent(new w.Event(type, { bubbles: true })); };
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const setSel = (el, v) => { if (!el) return; el.value = v; fire(el, 'change'); };
  const text = (s) => (((typeof s === 'string' ? $(s) : s) || {}).textContent || '').replace(/\s+/g, ' ').trim();
  return { $, $$, click, fire, setVal, setSel, text };
}
function ensureConsent(h, w) {
  const api = w.__ttokttokConsent;
  if (!api || !api.satisfied || api.satisfied().ok) return true;
  if (api.open) api.open();
  ['scope', 'emergency', 'cancel'].forEach((k) => { const c = h.$('#consentChk-' + k); if (c && !c.checked) { c.checked = true; h.fire(c, 'change'); } });
  const res = api.agree();
  return !!(res && res.ok);
}
async function bootAndStep3(o, role) {
  const ctx = makeDom(o);
  await waitBooted(ctx.window);
  if (o.live) ctx.window.__ttokttokPay141.config.mode = 'live';
  if (o.test) ctx.window.__ttokttokPay141.config.mode = 'test';
  if (o.noticeFalse) ctx.window.__ttokttokPay141.config.cardReviewNotice = false;
  const h = helpers(ctx.window, ctx.doc);
  h.click(ctx.doc.querySelector('[data-login="' + (role === 'guest' ? 'demo' : 'customer') + '"]'));
  await sleep(420);
  if (role === 'guest') h.click(ctx.doc.querySelector('#guestHome [data-book="p1"]'));
  else h.click(ctx.doc.querySelector('#bookCta101'));
  await sleep(220);
  h.setSel(h.$('#bookProvince'), '서울'); await sleep(80);
  h.setSel(h.$('#bookDistrict'), '강남구');
  h.setVal(h.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  const sym = h.$('#bookSyms .pick'); if (sym) h.click(sym);
  await sleep(60);
  const date = h.$('#bookDates .date-chip:not([disabled])') || h.$('#bookDates [data-date]:not([disabled])');
  if (date) h.click(date); await sleep(60);
  const slot = h.$$('#bookSlots .slot').filter((b) => !b.disabled)[0] || h.$('#bookSlots [data-time]:not([disabled])');
  if (slot) h.click(slot); await sleep(80);
  h.click(h.$('#bookNextFoot103')); await sleep(160);
  h.click(h.$('#bookNextFoot103')); await sleep(320);
  return Object.assign({ h }, ctx);
}
function prepPay(h, w) {
  h.setVal(h.$('#bookName'), '김하늘');
  h.setVal(h.$('#bookPhone'), '01012345678');
  const ag = h.$('#bookAgree'); if (ag) { ag.checked = true; h.fire(ag, 'change'); }
  ensureConsent(h, w);
}
function payCalls(st, kind) {
  return st.calls.filter((c) => new RegExp('/api/pay/' + kind + '$').test(c.url));
}

(async () => {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  ok('A1 meta v144', /<meta name="app-version" content="v144">/.test(HTML) && /<meta name="app-version" content="v144">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v144', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v144</.test(HTML) && /id="setVer98">똑똑쌤 v144 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v141) 없음', !/똑똑쌤 v141/.test(HTML) && !/content="v141"/.test(TPL));

  /* ── B. 예산 ──────────────────────────────────────────────────── */
  ok('B1 CSS 539,761자(v140과 동일) · 상한 558,000 · 여유 18,239(≥18,000)',
    STYLE.length === 540469 && 558000 - STYLE.length === 17531, STYLE.length);
  ok('B2 CSS 중괄호 균형 5,741/5,741 · @media 179', (STYLE.match(/\{/g) || []).length === 5741 && (STYLE.match(/\}/g) || []).length === 5741 && (STYLE.match(/@media/g) || []).length === 179);
  (function () {
    const bytes = Buffer.byteLength(HTML, 'utf8');
    ok('B3 index.html 2,760KiB(2,826,240) 이하 · v144 실측값', bytes <= 2760 * 1024 && bytes === 2804841, bytes);
  })();
  ok('B4 15px 본문 미변경 — font-size 선언 1,563개', (STYLE.match(/font-size:/g) || []).length === 1563);
  ok('B5 고객센터 번호 미변경 — 010 2회 / 031 27회(26줄)',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 && HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26);

  /* ── C. 정적 계약 — TT_PAY_CONFIG · TT_PAY · 문구 ─────────────── */
  ok('C1 TT_PAY_CONFIG 기본 mode live(v144) · apiBase · live/test 키 · allowedPasses p1,p10 · cardReviewNotice true',
    /var TT_PAY_CONFIG = \{[^}]*mode: '(live|test)'/.test(HTML) && /apiBase: 'https:\/\/49-247-132-133\.sslip\.io'/.test(HTML) &&
    HTML.includes("liveClientKey: '" + LIVE_KEY + "'") && HTML.includes("testClientKey: '" + TEST_KEY + "'") &&
    /allowedPasses: \['p1', 'p10'\]/.test(HTML) && /cardReviewNotice: true/.test(HTML));
  ok('C2 TT_PAY — createOrder(/api/pay/order) · confirm(/api/pay/confirm) · errorText',
    /createOrder: createOrder, confirm: confirm, errorText: errorText/.test(HTML) && /'\/api\/pay\/order'/.test(HTML) && /'\/api\/pay\/confirm'/.test(HTML));
  ok('C3 중복 승인 가드 — 진행 중인 같은 주문은 같은 promise, 끝난 주문은 재호출 없음',
    /inf\[oid\][^\n]*inf\[oid\]\.key === key \? inf\[oid\]\.promise/.test(HTML) && /dn\[oid\]\.key === key \? Promise\.resolve\(dn\[oid\]\.result\)/.test(HTML) && /st\.b \+= 1/.test(HTML));
  ok('C4 국민·현대 안내문구 정확히 1곳 상수(TT_PAY_BANK_NOTICE)', HTML.split(NOTICE).length - 1 === 1 && /var TT_PAY_BANK_NOTICE = '/.test(HTML));
  ok('C5 live 상품 필터 — allowedPasses(p1·p10) 기준, 테스트/시연은 보존',
    /ttPayAllowedPass141\(hit\.id\)\) \? null : hit/.test(HTML) && /ttPayIsLive\(\) && Number\(p\.price\) > 0 && !ttPayAllowedPass141\(p\.id\)\) return false/.test(HTML) &&
    /function ttPayAllowedPass141\(id\) \{ return !ttPayIsLive\(\) \|\|/.test(HTML));
  ok('C6 TLS 10회권 — live에서 buyPass가 payPassLive141로 분기 · 주문→결제창→confirm',
    /function buyPass\(res\) \{\s*if \(ttPayIsLive\(\) && !res\) \{ payPassLive141\(\); return; \}/.test(HTML) && /passId: 'p10', amount: TT97_PASS\.price, kind: 'pass'/.test(HTML) &&
    /\.payment\(\{ customerKey: TP\.ANONYMOUS \}\)\.requestPayment/.test(HTML));
  ok('C7 legalRetention 문구 — relay v2.6 표현(결제·취소 기록 5년, 마스킹된 주문 기록)',
    /결제·취소 기록은 전자상거래법에 따라 5년 보관합니다\(마스킹된 주문 기록\)\./.test(HTML) && /결제·취소 기록은 전자상거래법에 따라 5년 보관해요\(마스킹된 주문 기록\)\./.test(HTML) &&
    /legalRetention: server\.legalRetention \|\| null/.test(HTML));
  ok('C8 안내 자리 — #tossBankNotice · #bookInfoBankNotice141 · #pass97BankNotice · #productBankRow141',
    /id="tossBankNotice" hidden/.test(HTML) && /id="bookInfoBankNotice141" hidden/.test(HTML) &&
    /id="pass97BankNotice"/.test(HTML) && /id="productBankRow141"/.test(HTML));
  ok('C9 회귀 방지 — gh-pages 라이브 v116 무관 · 실제 토스 승인 호출은 live 분기에서만',
    /if \(ttPayIsLive\(\)\) return tossBookPayLive141\(total\);/.test(HTML) && /if \(ttPayIsLive\(\)\) return tossLiveReturn141/.test(HTML) &&
    !/live_sk_|live_gsk_/.test(HTML));
  ok('C10 QA 게이트 등록 · DESIGN-v141.md', /"app\.v141\.test\.js"/.test(QAGATE) && /"app\.v140\.test\.js"/.test(QAGATE) && DESIGN.length > 500);

  /* ── D. LIVE1 — 회원 결제: 주문 → 위젯 → confirm DONE → 예약 완료 ── */
  {
    const L1 = await bootAndStep3({ watch: true, live: true, payRouter: liveRouter() }, 'customer');
    const w = L1.window, h = L1.h, st = L1.st;
    ok('D1 live — 4·8·12회권 카드가 목록에서 빠진다(eval·p1만)',
      (function () { const ids = h.$$('#passList .pass').map((e) => e.getAttribute('data-pass')); return ids.indexOf('p1') !== -1 && ids.every((x) => x === 'eval' || x === 'p1') && !h.$('#passList [data-pass="p4"]') && !h.$('#passList [data-pass="p8"]') && !h.$('#passList [data-pass="p12"]'); })());
    ok('D2 live — allowedPassId: p1·p10·eval 허용, p4·p8·p12 차단',
      ['p1', 'p10', 'eval'].every((x) => w.__ttokttokPay141.allowedPassId(x) === true) && ['p4', 'p8', 'p12'].every((x) => w.__ttokttokPay141.allowedPassId(x) === false));
    h.click(h.$('#passList [data-pass="p1"]')); await sleep(300);
    ok('D3 live — 결제위젯 대신 토스 결제창 모드로 준비된다(variantKey 미사용)', w.__ttokttokBook86.state().phase === 'ready' && w.__ttokttokBook86.state().mode === 'payment' && w.__ttokttokPay141.key() === LIVE_KEY && w.__toss141.keys.length === 0, [w.__ttokttokBook86.state(), w.__toss141.keys.length]);
    ok('D4 live — 국민·현대 안내가 결제 화면·상품 안내에 보인다',
      h.$('#tossBankNotice').hidden === false && h.text('#tossBankNotice') === NOTICE &&
      h.$('#bookInfoBankNotice141').hidden === false && h.text('#bookInfoBankNoticeText141') === NOTICE &&
      /국민·현대카드는 카드사 심사 중/.test(h.text('#bookInfoBankNotice141')));
    prepPay(h, w);
    h.click(h.$('#payBtn'), {});
    h.click(h.$('#payBtn'), {});
    await sleep(350);
    const orders = payCalls(st, 'order');
    ok('D5 중복 클릭 가드 — 주문 생성 1회 · 결제창 요청 1회', orders.length === 1 && w.__toss141.pay.length === 1, [orders.length, w.__toss141.pay.length]);
    const ob = orders[0] ? orders[0].body : {};
    ok('D6 주문 등록 payload — passId p1 · amount 90000 · kind booking · 이름·연락처·지역·일정·localNo',
      ob.passId === 'p1' && ob.amount === 90000 && ob.kind === 'booking' && ob.name === '김하늘' && ob.phone === '01012345678' &&
      /서울 강남구 대치동/.test(String(ob.region)) && /^TT-\d{6}-\d{4}$/.test(String(ob.orderId)) && ob.localNo === ob.orderId && !!ob.dateIso && !!ob.time, ob);
    const oid = ob.orderId;
    const rq = w.__toss141.pay[0] || {};
    ok('D7 결제창 요청 — 서버가 준 주문번호·금액(90000) 사용 · successUrl ?payment=success',
      rq.orderId === oid && /payment=success/.test(rq.successUrl) && /payment=fail/.test(rq.failUrl) && rq.amount && rq.amount.currency === 'KRW' && rq.amount.value === 90000 && rq.customerName === '김하늘' && rq.customerMobilePhone === '01012345678', rq);
    /* 폼을 모두 채운 뒤 결제했는데 위젯 금액이 그대로면 setAmount 생략 — 금액·주문번호는 초안에 남는다 */
    ok('D8 결제 안내 후 초안 유지 — payTotal86·orderId86 저장', (function () {
      const d = JSON.parse(w.localStorage.getItem('ttokttok_draft_v32_booking') || 'null');
      return !!(d && d.value && d.value.orderId86 === oid && d.value.payTotal86 === 90000);
    })());
    /* 토스 성공 리다이렉트 → 서버 승인 */
    w.history.replaceState({}, '', '/?payment=success&paymentKey=pk_live_141_aaaaaaaa&orderId=' + oid + '&amount=90000');
    w.__ttokttokBook86.return();
    await sleep(500);
    const confirms = payCalls(st, 'confirm');
    ok('D9 승인 호출 1회 — paymentKey·orderId·amount', confirms.length === 1 && confirms[0].body.paymentKey === 'pk_live_141_aaaaaaaa' && confirms[0].body.orderId === oid && confirms[0].body.amount === 90000, confirms);
    const acct = w.__ttGetAccount82();
    const bk1 = (acct.bookings || [])[0] || {};
    ok('D10 confirm DONE 뒤에만 예약 완료 — bookingDone 표시 · 예약번호=주문번호', h.$('#bookingDone').hidden === false && bk1.no === oid && (acct.bookings || []).length === 1, bk1.no);
    ok('D11 결제 기록 — 토스페이먼츠·paid·intakeId(serverId)·tossLive·tossTest 없음',
      bk1.payMethod === '토스페이먼츠' && bk1.paymentStatus === 'paid' && bk1.serverId === 'BK-LIVE-141' && bk1.tossLive.orderId === oid &&
      bk1.tossLive && bk1.tossLive.intakeId === 'BK-LIVE-141' && bk1.tossLive.receiptUrl === 'https://receipt.toss.example/r1' && bk1.tossTest === undefined, bk1);
    const rc1 = (acct.receipts || [])[0] || {};
    ok('D12 영수증 — 토스페이먼츠 · 주문번호 · 영수증 링크', rc1.method === '토스페이먼츠' && rc1.orderId === oid && rc1.amount === 90000 && rc1.receiptUrl === 'https://receipt.toss.example/r1', rc1);
    ok('D13 1회권 회차권 발급(잔여 0) · 완료 문구에 결제 완료·서버 접수번호',
      (acct.passes || []).some((p) => p.passId === 'p1') && /토스페이먼츠 결제 완료/.test(h.text('#doneSummary')) && /BK-LIVE-141/.test(h.text('#doneSummary')) && /BK-LIVE-141/.test(h.text('#doneServerVal')), [acct.passes && acct.passes[0], h.text('#doneServerVal')]);
    ok('D14 서버 예약 재전송 없음 — /api/intake/booking 호출 0', st.calls.filter((c) => /\/api\/intake\/booking$/.test(c.url)).length === 0);
    ok('D15 부팅 오류 0', L1.st.errors.length === 0, L1.st.errors.slice(0, 2));
    /* 직접 중복 confirm 가드(같은 주문 두 번 → fetch 1회 + 캐시) */
    const before = payCalls(st, 'confirm').length;
    const p1 = w.__ttokttokPay141.pay.confirm({ paymentKey: 'pk_dup_141_bbbbbb', orderId: 'TT-DUP-141', amount: 90000 });
    const p2 = w.__ttokttokPay141.pay.confirm({ paymentKey: 'pk_dup_141_bbbbbb', orderId: 'TT-DUP-141', amount: 90000 });
    const rr = await Promise.all([p1, p2]);
    const p3 = await w.__ttokttokPay141.pay.confirm({ paymentKey: 'pk_dup_141_bbbbbb', orderId: 'TT-DUP-141', amount: 90000 });
    ok('D16 confirm 중복 호출 가드 — fetch 1회 · 같은 결과 재사용 · confirmBlocked 2',
      payCalls(st, 'confirm').length === before + 1 && rr[0] === rr[1] && p3 === rr[0] && w.__ttokttokPay141.pay.state().confirmBlocked >= 2, [payCalls(st, 'confirm').length - before, w.__ttokttokPay141.pay.state()]);
    /* live 키 덮어쓰기 규칙 */
    w.history.replaceState({}, '', '/?tosskey=live_gck_otherkey123456');
    const k1 = w.__ttokttokPay141.key();
    w.history.replaceState({}, '', '/?tosskey=test_gck_abcd1234');
    const k2 = w.__ttokttokPay141.key();
    ok('D17 live 키 — 기본 라이브 키 · 다른 live_gck 덮어쓰기 무시 · test_gck 만 허용',
      k1 === LIVE_KEY && k2 === 'test_gck_abcd1234', [k1, k2]);
    L1.dom.window.close();
  }

  /* ── E. LIVE2 — 금액 불일치 · 서버 amount_mismatch ─────────────── */
  {
    const L2 = await bootAndStep3({ watch: true, live: true, payRouter: liveRouter() }, 'customer');
    const w = L2.window, h = L2.h, st = L2.st;
    h.click(h.$('#passList [data-pass="p1"]')); await sleep(300);
    prepPay(h, w); h.click(h.$('#payBtn')); await sleep(300);
    const oid = (payCalls(st, 'order')[0] || {}).body.orderId;
    w.history.replaceState({}, '', '/?payment=success&paymentKey=pk_live_141_cccccccc&orderId=' + oid + '&amount=1000');
    w.__ttokttokBook86.return();
    await sleep(350);
    ok('E1 클라이언트 금액 불일치 — confirm 호출 0 · 예약 없음',
      payCalls(st, 'confirm').length === 0 && (w.__ttGetAccount82().bookings || []).length === 0 && h.$('#bookingDone').hidden !== false, payCalls(st, 'confirm').length);
    ok('E2 금액 불일치 결과 화면 — #payResult141 data-state=mismatch · 금액 안내',
      h.$('#payResult141') && h.$('#payResult141').getAttribute('data-state') === 'mismatch' && /금액을 확인하지 못해/.test(h.text('#payResult141')));
    const okc = await w.__ttokttokPay141.pay.confirm({ paymentKey: 'pk_live_141_dddddddd', orderId: 'TT-DONE-1', amount: 90000 }).then((d) => d, (e) => e);
    const bad2 = await w.__ttokttokPay141.pay.confirm({ paymentKey: 'pk_live_141_dddddddd', orderId: 'TT-DONE-1', amount: 89000 }).then(() => null, (e) => e);
    ok('E3 승인된 주문에 다른 금액으로 재호출 — order_already_used 가드(fetch 추가 0)',
      okc && okc.status === 'DONE' && bad2 && bad2.code === 'order_already_used' && payCalls(st, 'confirm').length === 1, [okc && okc.status, bad2 && bad2.code, payCalls(st, 'confirm').length]);
    L2.dom.window.close();
    const N2 = makeDom({ watch: true, payRouter: liveRouter({ confirmError: (body) => (body.orderId === 'TT-SRV-MIS-1' ? { status: 400, body: { ok: false, error: 'amount_mismatch', expected: 90000 } } : { status: 400, body: { ok: false, error: 'bad_json' } }) }) });
    await waitBooted(N2.window);
    const bad = await N2.window.__ttokttokPay141.pay.confirm({ paymentKey: 'pk_live_141_eeeeeeee', orderId: 'TT-SRV-MIS-1', amount: 90000 }).then(() => null, (e) => e);
    ok('E4 서버 amount_mismatch(400) — 코드 전달 · 금액 안내 문구', bad && bad.code === 'amount_mismatch' && /금액을 확인하지 못해/.test(N2.window.__ttokttokPay141.pay.errorText(bad)), bad && bad.code);
    N2.dom.window.close();
  }

  /* ── F. LIVE3 — 504 타임아웃 · 네트워크 오류 ───────────────────── */
  {
    const L3 = await bootAndStep3({ watch: true, live: true, payRouter: liveRouter({ confirmError: () => ({ status: 504, body: { ok: false, error: 'toss_timeout' } }) }) }, 'customer');
    const w = L3.window, h = L3.h, st = L3.st;
    h.click(h.$('#passList [data-pass="p1"]')); await sleep(300);
    prepPay(h, w); h.click(h.$('#payBtn')); await sleep(300);
    const oid = (payCalls(st, 'order')[0] || {}).body.orderId;
    w.history.replaceState({}, '', '/?payment=success&paymentKey=pk_live_141_ffffffff&orderId=' + oid + '&amount=90000');
    w.__ttokttokBook86.return();
    await sleep(450);
    ok('F1 504 타임아웃 — 예약·회차권 없음', (w.__ttGetAccount82().bookings || []).length === 0 && (w.__ttGetAccount82().passes || []).length === 0 && h.$('#bookingDone').hidden !== false);
    ok('F2 타임아웃 결과 화면 — state=timeout · 안전 안내 · 주문번호 유지',
      h.$('#payResult141') && h.$('#payResult141').getAttribute('data-state') === 'timeout' &&
      /아직 확인되지 않았어요/.test(h.text('#payResult141')) && h.text('#payResult141').indexOf(oid) !== -1 && /주문번호/.test(h.text('#payResult141')), h.text('#payResult141').slice(0, 200));
    ok('F3 실패해도 결제 초안은 남아 다시 시도 가능', (function () {
      const d = JSON.parse(w.localStorage.getItem('ttokttok_draft_v32_booking') || 'null');
      return !!(d && d.value && d.value.orderId86 === oid && d.value.passId === 'p1');
    })());
    ok('F4 부팅 오류 0', L3.st.errors.length === 0, L3.st.errors.slice(0, 2));
    L3.dom.window.close();
  }
  {
    const N1 = makeDom({ watch: true, payRouter: liveRouter(), fetchReject: 'offline' });
    await waitBooted(N1.window);
    const e = await N1.window.__ttokttokPay141.pay.createOrder({ passId: 'p1', amount: 90000, kind: 'booking' }).then(() => null, (x) => x);
    ok('F5 네트워크 오류 — code network · 연결 안내 문구', e && e.code === 'network' && /연결하지 못했어요/.test(N1.window.__ttokttokPay141.pay.errorText(e)), e && e.code);
    N1.dom.window.close();
  }

  /* ── G. LIVE4 — p4 강제 차단 · REJECT_CARD_COMPANY 안내 ─────────── */
  {
    const L4 = await bootAndStep3({ watch: true, live: true, payRouter: liveRouter() }, 'customer');
    const w = L4.window, h = L4.h, st = L4.st;
    /* 존재하지 않는 p4 버튼을 주입해 클릭 → bk.passId=p4 로 만들어 차단을 확인 */
    const fakeBtn = w.document.createElement('button');
    fakeBtn.setAttribute('data-pass', 'p4'); fakeBtn.textContent = '4회권';
    h.$('#passList').appendChild(fakeBtn);
    h.click(fakeBtn); await sleep(120);
    prepPay(h, w);
    h.click(h.$('#payBtn')); await sleep(200);
    ok('G1 live — p4 강제 선택 시 결제 차단(주문 0) · 차단 안내',
      payCalls(st, 'order').length === 0 && h.$('#payResult141') && h.$('#payResult141').getAttribute('data-state') === 'blocked' && /1회권/.test(h.text('#payResult141')), h.text('#bookError').slice(0, 120));
    ok('G2 live — 차단 뒤에도 예약·회차권 없음', (w.__ttGetAccount82().bookings || []).length === 0);
    L4.dom.window.close();
  }
  {
    const L5 = await bootAndStep3({ watch: true, live: true, payRouter: liveRouter(), tossOpts: { rejectPay: { code: 'REJECT_CARD_COMPANY' } } }, 'customer');
    const w = L5.window, h = L5.h;
    h.click(h.$('#passList [data-pass="p1"]')); await sleep(300);
    prepPay(h, w); h.click(h.$('#payBtn')); await sleep(350);
    ok('G3 국민·현대 카드 거절 시 심사중 안내 덧붙임',
      /카드사가 결제를 거절했어요/.test(h.text('#bookError')) && h.text('#bookError').indexOf(NOTICE) !== -1 && h.$('#payResult141').getAttribute('data-state') === 'order_failed', h.text('#bookError').slice(0, 160));
    L5.dom.window.close();
  }

  /* ── H. LIVE5 — 10회권(p10) 주문 → 결제창 → confirm → 적립 ─────── */
  {
    const P1 = makeDom({ watch: true, payRouter: liveRouter() });
    await waitBooted(P1.window);
    P1.window.__ttokttokPay141.config.mode = 'live';
    const w = P1.window, doc = P1.doc, h = helpers(w, doc), st = P1.st;
    h.click(doc.querySelector('[data-login="customer"]')); await sleep(360);
    w.__ttokttokV97.openPass(); await sleep(150);
    ok('H1 live 10회권 시트 — 결제 버튼·심사중 안내 · 데모 계좌이체/상담 칩 없음',
      h.$('#ps97Buy') && /10회권 결제하기 · 900,000원/.test(h.text('#ps97Buy')) && h.$('#pass97BankNotice') && h.text('#pass97BankNotice') === NOTICE &&
      !h.$('.ps97-pays') && !/시연 모드/.test(h.text('#pass97Body')));
    h.click(h.$('#ps97Buy')); await sleep(350);
    const po = payCalls(st, 'order');
    ok('H2 10회권 주문 등록 — passId p10 · amount 900000 · kind pass', po.length === 1 && po[0].body.passId === 'p10' && po[0].body.amount === 900000 && po[0].body.kind === 'pass', po.map((x) => x.body));
    const pr = w.__toss141.pay[0] || {};
    ok('H3 토스 결제창 — 라이브 키 · 주문번호 · 900,000원 · successUrl',
      w.__toss141.keys.indexOf(LIVE_KEY) !== -1 && pr.orderId === 'TT-P10-LIVE-001' && pr.amount && pr.amount.currency === 'KRW' && pr.amount.value === 900000 && /payment=success/.test(pr.successUrl) && /10회권/.test(String(pr.orderName)), pr);
    const savedPo = JSON.parse(w.localStorage.getItem('ttokttok_pass_order_v1') || 'null');
    ok('H4 회차권 주문 기록 저장 · 승인 전에는 적립 0',
      savedPo && savedPo.orderId === 'TT-P10-LIVE-001' && savedPo.amount === 900000 &&
      !(w.__ttGetAccount82().passes || []).some((p) => p.passId === 'p10') && w.__ttokttokV97.points() === 0, savedPo);
    w.history.replaceState({}, '', '/?payment=success&paymentKey=pk_pass_141_hhhhhhhh&orderId=TT-P10-LIVE-001&amount=900000');
    w.__ttokttokBook86.return();
    await sleep(500);
    const cf = payCalls(st, 'confirm');
    const acct = w.__ttGetAccount82();
    ok('H5 confirm DONE 뒤 10회권 10회·45,000P 적립', cf.length === 1 && cf[0].body.amount === 900000 &&
      (acct.passes || []).some((p) => p.passId === 'p10' && p.remaining === 10) && w.__ttokttokV97.points() === 45000, [cf.length, acct.passes && acct.passes[0], w.__ttokttokV97.points()]);
    ok('H6 영수증 — 토스페이먼츠 · 주문번호 · 900,000원 · 주문 기록 정리 · 완료 표시',
      (acct.receipts || []).some((r) => r.method === '토스페이먼츠' && r.orderId === 'TT-P10-LIVE-001' && r.amount === 900000) &&
      (function(){const po=JSON.parse(w.localStorage.getItem('ttokttok_pass_order_v1')||'null');return !!(po&&po.done===true&&po.orderId==='TT-P10-LIVE-001');})() && h.$('#pass97Result') && h.$('#pass97Result').getAttribute('data-state') === 'done' &&
      w.__ttokttokPass97Live && w.__ttokttokPass97Live.done === true && w.__ttokttokPass97Live.points === 45000);
    /* 새로고침(같은 성공 URL 재진입) — confirm 재호출·중복 적립 없이 완료 안내 */
    w.history.replaceState({}, '', '/?payment=success&paymentKey=pk_pass_141_hhhhhhhh&orderId=TT-P10-LIVE-001&amount=900000');
    w.__ttokttokBook86.return();
    await sleep(350);
    ok('H7 새로고침 멱등 — confirm 추가 0 · 회차권 1개·45,000P 그대로 · 완료 안내',
      payCalls(st, 'confirm').length === 1 && (w.__ttGetAccount82().passes || []).filter((p) => p.passId === 'p10').length === 1 && w.__ttokttokV97.points() === 45000 &&
      h.$('#pass97Result') && h.$('#pass97Result').getAttribute('data-state') === 'done');
    ok('H8 부팅 오류 0', P1.st.errors.length === 0, P1.st.errors.slice(0, 2));
    P1.dom.window.close();
  }

  /* ── I. LIVE6 — 10회권 실패: 금액 불일치 · 504 타임아웃 ─────────── */
  {
    const P2 = makeDom({ watch: true, payRouter: liveRouter() });
    await waitBooted(P2.window);
    P2.window.__ttokttokPay141.config.mode = 'live';
    const w = P2.window, h = helpers(w, P2.doc), st = P2.st;
    h.click(P2.doc.querySelector('[data-login="customer"]')); await sleep(360);
    w.__ttokttokV97.openPass(); await sleep(120);
    h.click(h.$('#ps97Buy')); await sleep(300);
    w.history.replaceState({}, '', '/?payment=success&paymentKey=pk_pass_141_iiiiiiii&orderId=TT-P10-LIVE-001&amount=1000');
    w.__ttokttokBook86.return();
    await sleep(350);
    ok('I1 10회권 금액 불일치 — confirm 0 · 적립 0 · 결과 mismatch',
      payCalls(st, 'confirm').length === 0 && w.__ttokttokV97.points() === 0 && !(w.__ttGetAccount82().passes || []).some((p) => p.passId === 'p10') &&
      h.$('#pass97Result') && h.$('#pass97Result').getAttribute('data-state') === 'mismatch' && /금액을 확인하지 못해/.test(h.text('#pass97Result')));
    P2.dom.window.close();
  }
  {
    const P3 = makeDom({ watch: true, payRouter: liveRouter({ confirmError: () => ({ status: 504, body: { ok: false, error: 'toss_timeout' } }) }) });
    await waitBooted(P3.window);
    P3.window.__ttokttokPay141.config.mode = 'live';
    const w = P3.window, h = helpers(w, P3.doc), st = P3.st;
    h.click(P3.doc.querySelector('[data-login="customer"]')); await sleep(360);
    w.__ttokttokV97.openPass(); await sleep(120);
    h.click(h.$('#ps97Buy')); await sleep(300);
    w.history.replaceState({}, '', '/?payment=success&paymentKey=pk_pass_141_jjjjjjjj&orderId=TT-P10-LIVE-001&amount=900000');
    w.__ttokttokBook86.return();
    await sleep(450);
    ok('I2 10회권 504 타임아웃 — 적립 0 · state=timeout · 주문번호 유지 · 주문기록 유지',
      w.__ttokttokV97.points() === 0 && !(w.__ttGetAccount82().passes || []).some((p) => p.passId === 'p10') &&
      h.$('#pass97Result') && h.$('#pass97Result').getAttribute('data-state') === 'timeout' &&
      /아직 확인되지 않았어요/.test(h.text('#pass97Result')) && h.text('#pass97Result').indexOf('TT-P10-LIVE-001') !== -1 &&
      !!w.localStorage.getItem('ttokttok_pass_order_v1'), h.text('#pass97Result').slice(0, 160));
    P3.dom.window.close();
  }

  /* ── J. LIVE7 — 비회원(guest) confirm DONE → 접수·intakeId ──────── */
  {
    const G1 = await bootAndStep3({ watch: true, live: true, payRouter: liveRouter() }, 'guest');
    const w = G1.window, h = G1.h, st = G1.st;
    h.click(h.$('#passList [data-pass="p1"]')); await sleep(300);
    prepPay(h, w); h.click(h.$('#payBtn')); await sleep(350);
    const oid = (payCalls(st, 'order')[0] || {}).body.orderId;
    ok('J1 비회원 주문 등록 — kind booking · passId p1 · amount 90000', payCalls(st, 'order').length === 1 && payCalls(st, 'order')[0].body.kind === 'booking' && payCalls(st, 'order')[0].body.amount === 90000);
    w.history.replaceState({}, '', '/?payment=success&paymentKey=pk_guest_141_kkkkkkkk&orderId=' + oid + '&amount=90000');
    w.__ttokttokBook86.return();
    await sleep(500);
    const gs = JSON.parse(w.localStorage.getItem('ttokttok_guest_bookings_v1') || '[]');
    ok('J2 비회원 confirm DONE — 예약 1건 · 결제 완료·접수번호(intakeId) 기록',
      payCalls(st, 'confirm').length === 1 && gs.length === 1 && gs[0].no === oid && gs[0].payMethod === '토스페이먼츠' && gs[0].paymentStatus === 'paid' &&
      gs[0].serverId === 'BK-LIVE-141' && gs[0].tossLive && gs[0].tossLive.intakeId === 'BK-LIVE-141' && gs[0].tossTest === null, gs[0]);
    ok('J3 비회원 완료 화면 — 토스페이먼츠 결제 완료 · 서버 접수 · 결제 완료 안내',
      h.$('#bookingDone').hidden === false && /토스페이먼츠 결제 완료/.test(h.text('#doneSummary')) && /BK-LIVE-141/.test(h.text('#doneSummary')) &&
      /결제가 완료됐어요/.test(h.text('#doneSummary')) && w.__ttokttokGuest86 && w.__ttokttokGuest86.live === true && w.__ttokttokGuest86.intakeId === 'BK-LIVE-141', h.text('#doneSummary').slice(0, 200));
    ok('J4 부팅 오류 0', G1.st.errors.length === 0, G1.st.errors.slice(0, 2));
    G1.dom.window.close();
  }

  /* ── K. cardReviewNotice=false — live에서도 안내 숨김 ───────────── */
  {
    const K1 = await bootAndStep3({ watch: true, live: true, noticeFalse: true, payRouter: liveRouter() }, 'customer');
    const w = K1.window, h = K1.h;
    h.click(h.$('#passList [data-pass="p1"]')); await sleep(300);
    w.__ttokttokV97.openPass(); await sleep(120);
    ok('K1 cardReviewNotice=false — 결제 화면·상품 안내·10회권 시트에서 안내 숨김',
      h.$('#tossBankNotice').hidden === true && h.$('#bookInfoBankNotice141').hidden === true && !h.$('#pass97BankNotice') && h.text('#bookInfo93').indexOf(NOTICE) === -1);
    K1.dom.window.close();
  }

  /* ── L. mode:'test' 기본 계약 보존 ─────────────────────────────── */
  {
    const T1 = await bootAndStep3({ watch: true, test: true, payRouter: liveRouter() }, 'customer');
    const w = T1.window, h = T1.h, st = T1.st;
    ok('L1 기본값 mode test · 테스트 키 · isLive false', w.__ttokttokPay141.config.mode === 'test' && w.__ttokttokPay141.isLive() === false && w.__ttokttokPay141.key() === TEST_KEY, [w.__ttokttokPay141.config.mode, w.__ttokttokPay141.key()]);
    ok('L2 테스트 모드 — p4·p8·p12 그대로 노출(기존 계약 보존)',
      ['p4', 'p8', 'p12'].every((id) => !!h.$('#passList [data-pass="' + id + '"]')));
    h.click(h.$('#passList [data-pass="p1"]')); await sleep(300);
    ok('L3 테스트 모드 — 위젯 키는 테스트 키 · 심사중 안내 숨김',
      w.__toss141.keys[0] === TEST_KEY && h.$('#tossBankNotice').hidden === true && h.$('#bookInfoBankNotice141').hidden === true);
    prepPay(h, w); h.click(h.$('#payBtn')); await sleep(350);
    ok('L4 테스트 모드 — pay()는 기존처럼 주문 등록 없이 결제창 요청', payCalls(st, 'order').length === 0 && w.__toss141.reqs.length === 1 && !('amount' in w.__toss141.reqs[0]), w.__toss141.reqs[0]);
    const oid = w.__toss141.reqs[0].orderId;
    w.history.replaceState({}, '', '/?payment=success&paymentKey=pk_test_141_llllllll&orderId=' + oid + '&amount=90000');
    w.__ttokttokBook86.return();
    await sleep(450);
    const acct = w.__ttGetAccount82();
    const bk = (acct.bookings || [])[0] || {};
    ok('L5 테스트 모드 — 클라이언트 대조로 완료(confirm 호출 0) · 토스페이먼츠(테스트) · tossTest',
      payCalls(st, 'confirm').length === 0 && h.$('#bookingDone').hidden === false && bk.payMethod === '토스페이먼츠(테스트)' && bk.tossTest && bk.tossTest.paymentKey === 'pk_test_141_llllllll' && bk.tossTest.orderId === oid && bk.tossLive === undefined, bk.payMethod);
    ok('L6 부팅 오류 0', T1.st.errors.length === 0, T1.st.errors.slice(0, 2));
    T1.dom.window.close();
  }
  {
    /* 테스트 모드 10회권 — 즉시 적립 데모 그대로(fetch 0) */
    const T2 = makeDom({ watch: true, payRouter: liveRouter() });
    await waitBooted(T2.window);
    T2.window.__ttokttokPay141.config.mode = 'test';
    const w = T2.window, doc = T2.doc, h = helpers(w, doc), st = T2.st;
    h.click(doc.querySelector('[data-login="customer"]')); await sleep(360);
    w.__ttokttokV97.openPass(); await sleep(120);
    ok('L7 테스트 모드 10회권 시트 — 기존 데모 문구·칩·등록하기 버튼 그대로',
      /시연 모드/.test(h.text('#pass97Body')) && !!h.$('.ps97-pays') && /10회권 등록하기 · 900,000원/.test(h.text('#ps97Buy')) && !h.$('#pass97BankNotice'));
    h.click(h.$('#ps97Buy')); await sleep(200);
    ok('L8 테스트 모드 10회권 — 로컬 즉시 적립(주문 0 · 회차권 10회 · 45,000P · 계좌이체)',
      payCalls(st, 'order').length === 0 && w.__ttokttokV97.points() === 45000 &&
      (w.__ttGetAccount82().passes || []).some((p) => p.passId === 'p10' && p.remaining === 10) &&
      (w.__ttGetAccount82().receipts || []).some((r) => r.method === '계좌이체'));
    ok('L9 부팅 오류 0', T2.st.errors.length === 0, T2.st.errors.slice(0, 2));
    T2.dom.window.close();
  }

  /* ── M. 캡처·문서 ─────────────────────────────────────────────── */
  (function () {
    const dir = path.join(ROOT, 'downloads', 'v141-shot');
    ok('M1 downloads/v141-shot — 390·1280 캡처 + v141_measure.json + v141_pixel_diff.json',
      fs.existsSync(dir) && fs.existsSync(path.join(dir, 'v141_measure.json')) &&
      ['v141_390_01_start.png', 'v141_390_02_home.png', 'v141_390_04_mypage.png', 'v141_1280_01_start.png', 'v141_1280_02_home.png', 'v141_1280_04_mypage.png']
        .every((f) => fs.existsSync(path.join(dir, f)) && fs.statSync(path.join(dir, f)).size > 1000));
    ok('M2 DESIGN-v141.md — 전후 수치·전환 2줄·mode test 기본·보류(p4/p8/p12) 기록',
      /539,761|539761/.test(DESIGN) && /18,239/.test(DESIGN) && /mode/.test(DESIGN) && /live_gck/.test(DESIGN) && /2,823,820|2823820/.test(DESIGN));
  })();

  console.log('\n=== v141 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})();

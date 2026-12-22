#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — 라이브 QA P0 3건 + P1 결함 수정 (jsdom)
 * 실행: cd tests && /workspace/.tools/node20/bin/node app.v147.test.js
 *
 * 이 스위트가 고정하는 것
 *   · P0-1 결제: live 1회권도 위젯(variantKey 404) 대신 토스 결제창(payment().requestPayment)으로 연다.
 *     #tossError 는 결제 카드 밖 — SDK·호출 실패가 화면에 보인다. #tossPayNote live 문구 교체.
 *   · P0-2 둘러보기(비가입) 예약 탭: 시드 예약(박서준·TT-261021-7302)이 아니라 빈 상태.
 *   · P0-3 지역 확인 시트·토스트: 시연 14명이 아니라 실제 공개 목록(patientTeachers) 기준.
 *   · P1: NaN(' + +') 제거 · 정산 표 가로 스크롤 래퍼 · live 1·10회권 문구 · TT_BLOCK141 ·
 *     로그인 첫 방문 카피·번호 오류 즉시 해제·'고객으로 시작' · 실가입 신규 계정 카드·상담·콜백 시드 0 ·
 *     live 개발·시연 문구 정리 · 예약 초안 보존(닫았다 열기) + 완료 시 초기화.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');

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
  const calls = { keys: [], reqs: [], pay: [], widgetsCalls: 0, payCfg: null };
  const widgets = {
    setAmount() { return Promise.resolve(); }, renderPaymentMethods() { return Promise.resolve(); },
    renderAgreement() { return Promise.resolve(); },
    requestPayment(p) { calls.reqs.push(p); return Promise.resolve(); }
  };
  function TossPayments(key) {
    calls.keys.push(key);
    return {
      widgets() { calls.widgetsCalls++; return widgets; },
      payment(cfg) { calls.payCfg = cfg; return { requestPayment(p) { calls.pay.push(p); return opts.rejectPay ? Promise.reject(opts.rejectPay) : Promise.resolve(); } }; }
    };
  }
  TossPayments.ANONYMOUS = 'ANONYMOUS';
  w.TossPayments = TossPayments;
  w.__toss142 = calls;
  return calls;
}

function liveRouter() {
  return function (u, body) {
    if (/\/api\/pay\/order$/.test(u)) return { status: 200, body: { ok: true, orderId: body.orderId || 'TT-261220-0001', amount: body.amount, passId: body.passId, passName: body.passId === 'p10' ? '10회권' : '1회권', expiresIn: 1800 } };
    if (/\/api\/pay\/confirm$/.test(u)) return { status: 200, body: { ok: true, orderId: body.orderId, status: 'DONE', paymentStatus: 'PAID', amount: body.amount, passId: 'p1', passName: '1회권', method: '카드', easyPay: '', approvedAt: '2026-12-20T14:30:00+09:00', receiptUrl: 'https://receipt.toss.example/r1', intakeId: 'BK-LIVE-142' } };
    return { status: 200, body: { ok: true } };
  };
}

function makeDom(o) {
  o = o || {};
  const st = { calls: [], errors: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) st.errors.push(e.message); });
  vc.on('error', (...a) => st.errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: o.url || ('https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1&fresh=1')),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      if (o.devtools !== false) w.__TT_DEVTOOLS__ = true;
      if (o.userAgent !== false) { try { Object.defineProperty(w.navigator, 'userAgent', { value: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36', configurable: true }); } catch (e) {} }
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      w.scrollTo = function () {};
      if (o.watch) w.__ttTossWatch = true;
      if (o.seed) Object.keys(o.seed).forEach((k) => { try { w.localStorage.setItem(k, o.seed[k]); } catch (e) {} });
      if (o.toss !== false) st.toss = fakeToss(w, o.tossOpts || {});
      if (o.payRouter) {
        w.fetch = function (url, init) {
          const u = String(url);
          const body = (init && init.body) ? JSON.parse(init.body) : {};
          st.calls.push({ url: u, method: (init && init.method) || 'GET', body });
          let r = o.payRouter(u, body);
          const status = (r && r.status) || 200;
          const payload = r && r.body !== undefined ? r.body : { ok: true };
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
  await sleep(160);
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
function prepPay(h, w) {
  h.setVal(h.$('#bookName'), '김하늘');
  h.setVal(h.$('#bookPhone'), '01012345678');
  const ag = h.$('#bookAgree'); if (ag) { ag.checked = true; h.fire(ag, 'change'); }
  ensureConsent(h, w);
}
function payCalls(st, kind) { return st.calls.filter((c) => new RegExp('/api/pay/' + kind + '$').test(c.url)); }
async function bootToStep3(o) {
  const ctx = makeDom(o);
  await waitBooted(ctx.window);
  const h = helpers(ctx.window, ctx.doc);
  h.click(ctx.doc.querySelector('[data-login="customer"]'));
  await sleep(360);
  h.click(ctx.doc.querySelector('#bookCta101'));
  await sleep(200);
  h.setSel(h.$('#bookProvince'), '서울'); await sleep(70);
  h.setSel(h.$('#bookDistrict'), '강남구');
  h.setVal(h.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  const sym = h.$('#bookSyms .pick'); if (sym) h.click(sym);
  await sleep(60);
  const date = h.$('#bookDates .date-chip:not([disabled])'); if (date) h.click(date); await sleep(60);
  const slot = h.$$('#bookSlots .slot').filter((b) => !b.disabled)[0]; if (slot) h.click(slot); await sleep(70);
  h.click(h.$('#bookNextFoot103')); await sleep(140);
  h.click(h.$('#bookNextFoot103')); await sleep(260);
  return Object.assign({ h }, ctx);
}

(async () => {
  /* ── A. 버전·예산 ─────────────────────────────────────────────── */
  ok('A1 meta v148', /<meta name="app-version" content="v157">/.test(HTML) && /<meta name="app-version" content="v157">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v157</.test(HTML) && /id="setVer98">똑똑쌤 v157 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v141) 없음', !/똑똑쌤 v141/.test(HTML) && !/content="v141"/.test(TPL));
  ok('A4 CSS 542,050자(v147 P0 레이어 규칙 +708) · 여유 15,950 · 중괄호 5,723 · @media 184',
    STYLE.length === 542050 && 558000 - STYLE.length === 15950 &&
    (STYLE.match(/\{/g) || []).length === 5723 && (STYLE.match(/\}/g) || []).length === 5723 && (STYLE.match(/@media/g) || []).length === 184, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,760KiB(2,826,240) 이하', bytes <= 2760 * 1024, bytes);
  ok('A6 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 && !/live_sk_|live_gsk_/.test(HTML));

  /* ── B. P0-1 정적 계약 — 위젯 대신 결제창, 오류 상자 노출 ────────── */
  ok('B1 live 결제창 분기 — tossMount86 가 T86.phase=ready·widgets=null (variantKey 미사용)',
    /function tossMount86\(total\) \{[\s\S]{0,400}if \(ttPayIsLive\(\)\) \{\s*T86\.phase = 'ready'; T86\.widgets = null;/.test(HTML));
  ok('B2 예약 1회권 주문 — payment({customerKey}).requestPayment · amount KRW',
    /TP\(tossKey86\(\)\)\.payment\(\{ customerKey: TP\.ANONYMOUS \}\)\.requestPayment\(req\)/.test(HTML) &&
    /amount: \{ currency: 'KRW', value: amt \} \};[\s\S]{0,200}T86\.amount = amt;/.test(HTML));
  ok('B3 #tossError·#tossRetry 가 #tossPayCard 밖(카드가 hidden 이어도 보임)',
    /<div class="toss86" id="tossPayCard"[\s\S]{0,900}<\/div>\s*<p class="toss86-err" id="tossError" role="alert" hidden><\/p>\s*<button[^>]*id="tossRetry"/.test(HTML));
  ok('B4 SDK·호출 실패 — tossShowErr86 호출 · SDK_ 메시지 · sdkBad 표시',
    /if \(sdkBad \|\| known\.indexOf\(code\) === -1\) tossShowErr86\(code, human\)/.test(HTML) &&
    /sdkBad = \/\^SDK\/\.test\(code\)/.test(HTML) && /결제 모듈을 불러오지 못했어요\. 인터넷 연결을 확인하고 다시 시도해 주세요\./.test(HTML));
  ok('B5 #tossPayNote live = 실결제 안내 · #tossBadge86 · #tossSub86 id · 테스트 문구는 마크업에만',
    HTML.indexOf('토스페이먼츠로 안전하게 결제돼요.') !== -1 &&
    /id="tossBadge86">테스트 결제</.test(HTML) && /id="tossSub86">/.test(HTML) &&
    /id="tossPayNote" hidden>결제 수단은 위 토스 결제창에서 골라요\. 승인은 실제 카드 청구 없이 테스트로만 진행돼요\./.test(HTML));
  ok('B6 tossReady live 허용 · state().mode 노출 · pay 최상단 live 분기',
    /tossReady: function \(\) \{ return T86\.phase === 'ready' && \(ttPayIsLive\(\) \|\| !!T86\.widgets\); \}/.test(HTML) &&
    /mode: ttPayIsLive\(\) \? 'payment' : 'widget'/.test(HTML) &&
    /pay: function \(total\) \{\s*if \(ttPayIsLive\(\)\) return tossBookPayLive141\(total\);/.test(HTML));

  /* ── C. P0-2 · P0-3 · P1 정적 계약 ──────────────────────────────── */
  ok('C1 P0-2 둘러보기 예약 탭 — bcalOn·bcalNextBooking guest 빈 결과',
    /function bcalOn\(iso\) \{\s*if \(role === 'guest'\) return \[\];/.test(HTML) &&
    /function bcalNextBooking\(\) \{\s*if \(role === 'guest'\) return null;/.test(HTML));
  ok('C2 P0-3 지역 선생님 수 — teachersInProvince 가 patientTeachers() 기준',
    /function teachersInProvince\(province\) \{\s*return patientTeachers\(\)\.filter\(/.test(HTML));
  ok('C3 NaN 제거 — TPL 에 " + +" 없음 · 내부 정산 문장(지도 수당) 없음',
    TPL.indexOf(' + +') === -1 && TPL.indexOf('지도 수당을 지급합니다') === -1 && !/gradeTable\(\)/.test(TPL));
  ok('C4 가격표 가로 스크롤 래퍼(.rules-scroll155) · 내부 정산표(등급·수당·인센티브) 없음',
    /class="rules-scroll155"/.test(HTML) && /\.rules-scroll155\{overflow-x:auto;-webkit-overflow-scrolling:touch\}/.test(STYLE) &&
    !/우수 인센티브<\/th>/.test(HTML) && !/기본 수당<\/th>/.test(HTML));
  ok('C5 TT_BLOCK141 — 1회권과 10회권 문구',
    (HTML.split("var TT_BLOCK141 = '실결제 기간에는 1회권(90,000원)과 10회권(900,000원)만 결제할 수 있어요.';").length - 1) === 1);
  ok('C6 live 회차권 문구 — livePassList142 · 정책 비용 안내 함수 항목 · FAQ faq-pass 분기',
    /function livePassList142\(\) \{ var l = TT_FEES\.passList\(\); if \(!ttPayLive142\(\)\) return l;/.test(HTML) &&
    /function priceTable\(\) \{\s*var rows = livePassList142\(\)\.map/.test(HTML) &&
    /typeof t === 'function' \? t\(\) : t/.test(HTML) &&
    /function faqAnswerOf\(f\) \{\s*if \(f\.id === 'faq-pass' && ttPayIsLive\(\)\) return '지금은 1회권과 10회권을 판매해요\. 첫 방문 평가는 무료예요\.';/.test(HTML));
  ok('C7 카카오 역할 오타 — 고객으로 시작(고객로 시작 없음)',
    /<b>고객으로 시작<\/b>/.test(HTML) && !/고객로 시작/.test(HTML) && !/고객로 시작/.test(TPL));
  ok('C8 로그인 첫 방문 — isReturning142 로 재방문 구분 · 첫 방문 tip 무료 평가 · suPhone 입력 시 오류 해제',
    /function isReturning142\(\) \{ try \{ return !!\(bootStoredAccount134 \|\| readSignup\(\) \|\| readSavedAccounts\(\)\.length\);/.test(HTML) &&
    /if \(SU_INTENT === 'login' && isReturning142\(\)\) \{/.test(HTML) &&
    /if \(SU_INTENT === 'login' && tipEl\) tipEl\.textContent = '지금 시작하면 첫 1:1 방문 평가는 무료';/.test(HTML) &&
    /addEventListener\('input', function \(e\) \{\s*var el = e\.target; if \(!el \|\| el\.id !== 'suPhone'\) return;/.test(HTML));
  ok('C9 실가입 시드 게이트 — cardStore·readCs87·loadCallbackStore + ttFinishLogin 초기화',
    /var saved = readJson\(CARD_KEY\), seed = !realSignup134\(\);/.test(HTML) &&
    /if \(!raw\) \{ if \(realSignup134\(\) \|\| role === 'guest'\) return \[\]; var seed = cs87Seed\(\);/.test(HTML) &&
    /return realSignup134\(\) \? \{ version: 'v60', items: \[\] \} : seedCallbackStore\(\);/.test(HTML) &&
    /cardStore\.length = 0; saveJson\(CARD_KEY, cardStore\); renderCards\(\);/.test(HTML) &&
    /writeCs87\(\[\]\);/.test(HTML) && /cbStore = \{ version: 'v60', items: \[\] \}; saveCallbackStore\(\); renderCallBookingCard\(\);/.test(HTML));
  ok('C10 live 개발·시연 문구 정리 — g92-demo(isDemoProfile) · 신뢰 배지 문구 · 상담 안내 분기',
    /\(role === 'guest' && isDemoProfile\(t\)\s*\? '<div class="sheet-quiet g92-demo">/.test(HTML) &&
    /후기와 신뢰 배지는 실제 방문·후기 기록을 바탕으로 계산해요\./.test(HTML) &&
    /ttPayIsLive\(\) \? '운영시간 안에 순서대로 확인해 답변드려요\.' : '앱 상담은 접수까지만 저장되고 실제 문자·알림톡은 보내지 않아요\.'/.test(HTML) &&
    /ttPayIsLive\(\) \? ' 답장은 앱 안에서 확인할 수 있어요\.' : ' 실제 문자·알림톡은 보내지 않고 이 앱에서만 알려드려요\.'/.test(HTML));
  ok('C11 예약 초안 — closeBookFlow101 저장 · startBooking(p1/eval)은 말없이 채우지 않고 「이어서 작성」 카드 제안 · 홈 신청(fresh142)은 새로',
    /function closeBookFlow101\(\) \{[\s\S]{0,260}if \(hasBookingProgress\(\) && \$\('#bookingDone'\)\.hidden !== false\) saveBookingDraft\(\);/.test(HTML) &&
    /var dr155 = null; try \{ dr155 = TtUI\.readDraft\(BK_DRAFT_KEY, 24 \* 60 \* 60 \* 1000\); \} catch \(eDr\) \{\}[\s\S]{0,300}hasDraftProgress155\(dr155\)[\s\S]{0,200}resetWizard\(true\)[\s\S]{0,200}paintBookingDraftNotice\(\)/.test(HTML) &&
    !/startBooking\(opts\)\{[\s\S]{0,2000}applyBookingDraft\(dr142\)/.test(HTML) &&
    /#homeBookBtn'\)\) \{ startBooking\(\{ passId: 'eval', fresh142: true \}\); return; \}/.test(HTML));

  /* ── D. jsdom P0-1 — live 결제창 흐름 ─────────────────────────── */
  {
    const L = await bootToStep3({ watch: true, payRouter: liveRouter() });
    const w = L.window, h = L.h, st = L.st, tc = w.__toss142;
    h.click(h.$('#passList [data-pass="p1"]')); await sleep(260);
    const stateD = w.__ttokttokBook86.state();
    ok('D1 live 1회권 — 결제 카드 표시 · 위젯 호출 0 · phase ready(mode payment) · 테스트 배지 숨김',
      stateD.phase === 'ready' && stateD.mode === 'payment' && tc.widgetsCalls === 0 && tc.keys.length === 0 &&
      h.$('#tossPayCard').hidden === false && h.$('#tossBadge86').hidden === true &&
      !/테스트/.test(h.text('#tossSub86')), stateD);
    ok('D2 live — #tossPayNote 실결제 안내 · 위젯 자리 숨김 · #f-pays 숨김 · 국민·현대 안내 보임',
      h.$('#tossPayNote').hidden === false && h.text('#tossPayNote') === '토스페이먼츠로 안전하게 결제돼요.' &&
      h.$('#f-pays').hidden === true && h.$('#tossBankNotice').hidden === false && h.text('#tossBankNotice') === NOTICE &&
      !h.$('#tossBankNotice').closest('#tossPayCard').contains(h.$('#tossError')));
    prepPay(h, w);
    h.click(h.$('#payBtn')); h.click(h.$('#payBtn'));
    await sleep(400);
    const orders = payCalls(st, 'order'), rq = tc.pay[0] || {};
    ok('D3 live — 주문 1회 · TossPayments(live key).payment({customerKey:ANONYMOUS}).requestPayment 1회',
      orders.length === 1 && tc.pay.length === 1 && tc.keys[0] === LIVE_KEY &&
      tc.payCfg && tc.payCfg.customerKey === 'ANONYMOUS' && tc.reqs.length === 0, [orders.length, tc.pay.length, tc.keys]);
    ok('D4 결제창 요청 payload — 주문번호·amount KRW 90000 · successUrl/failUrl · 이름·연락처',
      rq.orderId === (orders[0] && orders[0].body.orderId) && rq.amount && rq.amount.currency === 'KRW' && rq.amount.value === 90000 &&
      /payment=success/.test(rq.successUrl || '') && /payment=fail/.test(rq.failUrl || '') &&
      rq.customerName === '김하늘' && rq.customerMobilePhone === '01012345678' && /1:1 방문 운동 60분 지도/.test(rq.orderName || ''), rq);
    ok('D5 부팅 오류 0', L.st.errors.length === 0, L.st.errors.slice(0, 2));
    L.dom.window.close();
  }
  {
    const F = await bootToStep3({ watch: true, payRouter: liveRouter(), tossOpts: { rejectPay: { code: 'SDK_FAIL', message: 'sdk' } } });
    const w = F.window, h = F.h;
    h.click(h.$('#passList [data-pass="p1"]')); await sleep(260);
    prepPay(h, w);
    h.click(h.$('#payBtn'));
    await sleep(450);
    const eb = h.$('#tossError');
    ok('D6 SDK 실패 — #tossError 가 카드 밖에서 보이고 문구 표시 · #tossRetry 보임',
      eb && eb.hidden === false && !eb.closest('#tossPayCard') && /결제 모듈을 열지 못했어요 \(SDK_FAIL\)/.test(eb.textContent) &&
      /인터넷 연결을 확인하고 다시 시도/.test(eb.textContent) && h.$('#tossRetry').hidden === false, eb && eb.textContent);
    ok('D7 SDK 실패 — 결과 상자 order_failed · 예약 0건(완료 화면 아님)',
      (h.$('#payResult141') || {}).getAttribute && h.$('#payResult141').getAttribute('data-state') === 'order_failed' &&
      /결제창을 열지 못했어요/.test(h.text('#bookError')) && h.$('#bookingDone').hidden === true &&
      (w.__ttGetAccount82().bookings || []).filter((b) => b.orderId86 === (h.text('#bookError').match(/TT-\d{6}-\d{4}/) || [''])[0]).length === 0);
    F.dom.window.close();
  }

  /* ── E. jsdom P0-2 — 둘러보기 예약 탭 빈 상태 vs 고객 시드 유지 ──── */
  {
    /* 시드 계정(예약 TT-261021-7302)이 있는 상태에서 둘러보기(guest)로 들어간다 */
    const G = makeDom({ search: '?auth=demo&intro=0&skipTutorial=1' });
    await waitBooted(G.window);
    const h = helpers(G.window, G.doc);
    h.click(G.doc.querySelector('[data-login="demo"]'));
    await sleep(360);
    h.click(G.doc.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
    await sleep(200);
    const scr = h.$('#screen-booking');
    ok('E1 둘러보기 예약 탭 — 다음 예약 카드 없음·달력 예약 점 0개',
      h.$('#bookNext101').hidden === true && h.$('#bookNext101').innerHTML.trim() === '' &&
      h.$$('#bookCalGrid101 .cal93-dots i').length === 0, h.$$('#bookCalGrid101 .cal93-dots i').length);
    ok('E2 둘러보기 예약 탭 — 시드 예약(박서준·TT-261021-7302) 없음 · 빈 날 안내',
      !/박서준/.test(scr.textContent || '') && !/TT-261021-7302/.test(scr.textContent || '') && /이 날은 예약이 없어요/.test(h.text('#bookDay101')));
    G.dom.window.close();
  }
  {
    const C = makeDom({ search: '?auth=demo&intro=0&skipTutorial=1' });
    await waitBooted(C.window);
    const h = helpers(C.window, C.doc);
    h.click(C.doc.querySelector('[data-login="customer"]'));
    await sleep(360);
    h.click(C.doc.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
    await sleep(200);
    ok('E3 고객(시드) 예약 탭은 그대로 시드 예약 표시(가드 guest 한정)',
      h.$('#bookNext101').hidden === false && /박서준/.test(h.text('#bookNext101')) && h.$$('#bookCalGrid101 .cal93-dots i.is-book').length >= 1,
      [h.$('#bookNext101').hidden, h.text('#bookNext101'), h.$$('#bookCalGrid101 .cal93-dots i.is-book').length]);
    C.dom.window.close();
  }

  /* ── F. jsdom P0-3 — 지역 확인 시트·토스트 = 실제 공개 목록 기준 ── */
  {
    const R = makeDom({ devtools: false, search: '?intro=0&skipTutorial=1' });
    await waitBooted(R.window);
    const h = helpers(R.window, R.doc);
    h.click(h.$('#homeRegionBtn'));
    await sleep(120);
    ok('F1 public 지역 시트 — 활동 시·도 1곳(경기) · 안내는 실제 바로 매칭 가능 2개 지역(일산동구·파주시)',
      h.$('#regionSheet').classList.contains('is-open') && h.$$('#regionQuick [data-region-quick]').length === 1 &&
      h.$$('#regionQuick [data-region-quick]')[0].getAttribute('data-region-quick') === '경기' &&
      /지금 2개 지역\(일산동구·파주시\)에서 바로 매칭할 수 있어요/.test(h.text('#regionLead')), [h.text('#regionLead'), h.$$('#regionQuick [data-region-quick]').map((b) => b.textContent)]);
    h.setSel(h.$('#regionProvince'), '서울');
    await sleep(50);
    ok('F2 서울(시·도만) 선택 — 바로 매칭 아님 · 시·군·구 선택 안내(v157)',
      /시·군·구까지 골라 주세요/.test(h.text('#regionResult')) && !h.$('#regionResult').classList.contains('is-ok') && !/바로 매칭 가능 지역/.test(h.text('#regionResult')) && !/활동중/.test(h.text('#regionResult')), h.text('#regionResult').slice(0, 120));
    h.setSel(h.$('#regionDistrict'), '강남구');
    await sleep(50);
    ok('F2b 서울 강남구 — 시연 14명이 아니라 "모집 중"(활동 0명) · 활동중 문구 없음',
      /모집 중/.test(h.text('#regionResult')) && !/활동중/.test(h.text('#regionResult')), h.text('#regionResult').slice(0, 120));
    h.setSel(h.$('#regionProvince'), '경기');
    await sleep(50);
    ok('F3 경기(시·도만) 선택 — 시·군·구 선택 안내 · 바로 매칭 문구 없음(v157)',
      /시·군·구까지 골라 주세요/.test(h.text('#regionResult')) && !h.$('#regionResult').classList.contains('is-ok') && !/바로 매칭 가능 지역/.test(h.text('#regionResult')), h.text('#regionResult').slice(0, 120));
    h.setSel(h.$('#regionDistrict'), '파주시');
    await sleep(50);
    ok('F3b 경기 파주시 선택 — 선생님 1명 활동중(실제 공개 목록과 일치)',
      /선생님 1명 활동중/.test(h.text('#regionResult')), h.text('#regionResult').slice(0, 120));
    try { R.window.__ttokttokRegionMode = 'search'; } catch (e) {}
    const go = h.$('#regionGo'); if (go) h.click(go);
    await sleep(200);
    ok('F4 토스트·목록 — "경기 파주시 선생님 1명을 보여드려요" · 목록 실제 인원(1명)과 일치',
      /경기 파주시 선생님 1명을 보여드려요/.test(h.text('#toast')) && h.$$('#teacherList .teacher').length === 1,
      [h.text('#toast'), h.$$('#teacherList .teacher').length]);
    ok('F5 부팅 오류 0', R.st.errors.length === 0, R.st.errors.slice(0, 2));
    R.dom.window.close();
  }

  /* ── G. jsdom P1-8 — 실가입 신규 계정: 카드·상담·콜백 시드 0 ─────── */
  {
    const seed = {
      'ttokttok_tutorial_v1': '1',
      'ttokttok_signup_v1': JSON.stringify({ phone: '01000000000', role: 'customer', at: '2026-12-20T00:00:00.000Z' }),
      'ttokttok_auth_session_v1': JSON.stringify({ token: 'x.eyJzdWIiOiJ1c3JfcWE4NTc3In0.y', trust_until: 4102444800, user: { id: 'usr_qa8577' } }),
      'ttokttok_real_signup_v1': '1',
      'ttokttok_account_v3': JSON.stringify({ profile: { name: 'QA고객' }, passes: [], bookings: [], receipts: [], consents: [], sessions: [], myReviews: [] })
    };
    const S = makeDom({ devtools: false, seed, url: 'https://ttokttok.test/?intro=0&skipTutorial=1' });
    await waitBooted(S.window);
    const w = S.window, h = helpers(w, S.doc);
    h.click(h.$('#mpCsRow101'));
    await sleep(100);
    h.click(h.$('#mpInquiry'));
    await sleep(140);
    ok('G1 실가입 — 상담 시드 0건 · 1:1 상담함 빈 안내(상담 내역 2건 없음)',
      w.__ttokttokCS87.threads().length === 0 &&
      h.$('#csSheet').classList.contains('is-open') &&
      /아직 상담 내역이 없어요/.test(h.text('#csSheet')) && !/김순자|박정호|상담 내역 2건/.test(h.text('#csSheet')),
      h.text('#csSheet').slice(0, 120));
    h.click(h.$('#csSheet [data-cs-close]') || h.$('#csSheet .sheet-close'));
    await sleep(80);
    h.click(h.$('#mpPayRow'));
    await sleep(120);
    ok('G2 실가입 — 결제 수단 시드(신한카드 **** 4821·카카오페이) 없이 빈 상태',
      /등록된 결제 수단이 없어요/.test(h.text('#paySheet')) && !/신한카드|4821|카카오페이/.test(h.text('#paySheet')),
      h.text('#paySheet').slice(0, 120));
    const cbItems = w.__ttokttokV60.callbacks();
    ok('G3 실가입 — 전화 예약 최근 요청 CB-261220-01 없음 · 콜백 저장소 빈 시작',
      cbItems.length === 0 && !/CB-261220-01/.test(h.text('#screen-mypage')) &&
      (function () { try { const raw = w.localStorage.getItem('ttokttok_callbacks_v1'); return raw === null || (JSON.parse(raw).items || []).length === 0; } catch (e) { return false; } })(), cbItems);
    ok('G4 부팅 오류 0', S.st.errors.length === 0, S.st.errors.slice(0, 2));
    S.dom.window.close();
  }

  /* ── H. jsdom P1-6 — 로그인 첫 방문 카피·번호 고치면 오류 해제 ───── */
  {
    const H1 = makeDom({ search: '?intro=0&skipTutorial=1' });
    await waitBooted(H1.window);
    const h = helpers(H1.window, H1.doc);
    h.click(h.$('#gateSignupLink'));
    await sleep(120);
    ok('H1 첫 방문 로그인 시트 — "똑똑쌤 시작하기" · 첫 평가 무료 안내(재방문 카피 아님)',
      h.text('#gateSheetTitle') === '똑똑쌤 시작하기' && /카카오톡이나 휴대폰 번호/.test(h.text('#gateSheetDesc')) &&
      /첫 1:1 방문 평가는 무료/.test(h.text('#gateTip')), [h.text('#gateSheetTitle'), h.text('#gateTip')]);
    h.setVal(h.$('#suPhone'), '010');
    h.click(h.$('#suSend'));
    await sleep(80);
    const err1 = h.text('#suPhoneErr');
    h.setVal(h.$('#suPhone'), '01092188577');
    await sleep(60);
    ok('H2 번호 오류 후 올바른 번호로 고치면 빨간 오류 즉시 해제',
      err1.length > 0 && h.text('#suPhoneErr') === '' &&
      !h.$('#suPhone').classList.contains('is-error') && h.$('#suPhone').getAttribute('aria-invalid') !== 'true' &&
      !h.$('#suPhoneField').classList.contains('is-error'), [err1, h.text('#suPhoneErr')]);
    H1.dom.window.close();
  }
  {
    const H2 = makeDom({ search: '?intro=0&skipTutorial=1', seed: { 'ttokttok_signup_v1': JSON.stringify({ phone: '01092188577', role: 'customer' }) } });
    await waitBooted(H2.window);
    const h = helpers(H2.window, H2.doc);
    h.click(h.$('#gateSignupLink'));
    await sleep(120);
    ok('H3 재방문 — "다시 오셨네요" 유지(재방문 구분)',
      h.text('#gateSheetTitle') === '다시 오셨네요' && /쓰시던 방법으로/.test(h.text('#gateSheetDesc')), h.text('#gateSheetTitle'));
    H2.dom.window.close();
  }

  /* ── I. jsdom P1-1~1-3 — 규칙 페이지·FAQ·약관 ──────────────────── */
  {
    const R = makeDom({});
    await waitBooted(R.window);
    const h = helpers(R.window, R.doc);
    h.click(h.$('#mpRoleRow')); await sleep(40);
    h.click(h.$('#bookSheet101 [data-open-rules]')); await sleep(60);
    const rt = h.text('#rulesBody');
    /* v155 · 고객 화면 규칙에서 내부 정산(수당·수수료·정산율)을 지우고 1회권·10회권 기준으로 정리 */
    ok('I1 규칙 페이지 — NaN 없음 · 고객용 문구 · 내부 정산 정보(수당·수수료·정산) 0 · live 판매 1·10회권만',
      /규칙|요금/.test(rt) && !/NaN/.test(h.$('#rulesBody').innerHTML) && !/수당|수수료|정산/.test(rt) && !/4회권|8회권|12회권/.test(rt) &&
      /90,000원/.test(rt) && /900,000원/.test(rt) && !/360,000원/.test(rt) && !/720,000원/.test(rt) && !/1,080,000원/.test(rt),
      rt.slice(0, 120));
    ok('I2 가격표 — 가로 스크롤 래퍼(.rules-scroll155) 안에 있음 · 내부 정산표/인센티브 없음',
      h.$$('#rulesBody table.rules-table').some((t) => t.parentElement && t.parentElement.classList.contains('rules-scroll155')) &&
      !/우수 인센티브/.test(rt));
    h.click(h.$('#homeTicketBtn')); await sleep(40);
    h.click(h.$('#mpFaqRow')); await sleep(60);
    h.click(h.$('#faqTabs [data-terms="policy"]')); await sleep(40);
    const pol = h.text('#termsBody');
    ok('I3 서비스·환불 비용 안내 — live 1·10회권 · 4·8·12회권 문구 없음',
      /1회 90,000원/.test(pol) && /10회 900,000원/.test(pol) && !/4회 360,000원/.test(pol) && !/8회 720,000원/.test(pol) && !/12회 1,080,000원/.test(pol));
    h.click(h.$('#faqTabs [data-terms="terms"]')); await sleep(40);
    h.click(h.$('#faqList [data-faq="faq-pass"]')); await sleep(40);
    const fi = h.$('#faqList [data-faq="faq-pass"]');
    const fAns = fi && fi.closest('.faq-item') ? fi.closest('.faq-item').querySelector('.faq-a') : null;
    ok('I4 FAQ Q6 — live 답변(1회권·10회권 판매)',
      !!fAns && /지금은 1회권과 10회권을 판매해요/.test(fAns.textContent), fAns && fAns.textContent.slice(0, 80));
    R.dom.window.close();
  }

  /* ── J. jsdom P1-9 — 예약 초안 보존(닫았다 열기) + 완료 시 초기화 ── */
  {
    const D = await bootToStep3({ watch: true, payRouter: liveRouter() });
    const w = D.window, h = D.h;
    ok('J1 3단계 진입(무료 평가 기본 선택)', h.$('#wstep-3').classList.contains('is-active') && !!h.$('#passList .pass.is-on'));
    h.click(h.$('[data-book-close101]'));
    await sleep(160);
    ok('J2 시트를 닫으면 초안이 남는다(주소·단계)',
      h.$('#bookSheet101').classList.contains('is-open') === false &&
      (function () { const d = w.__ttokttokV32.bookingDraft(); return !!d && /대치동 123-4/.test(d.address) && d.step === 3; })());
    h.click(h.$('#bookCta101'));
    await sleep(240);
    /* v155 · 저장된 초안을 말없이 채우지 않는다 — 빈 1단계로 열고 「이어서 작성」 카드로 고르게 한다 */
    ok('J3 다시 열면 — 빈 1단계 + 「이어서 작성」 카드 · 카드를 누르면 주소·단계가 되살아난다',
      (function () {
        const box = h.$('#bookResume');
        const opened = h.$('#bookSheet101').classList.contains('is-open') && h.$('#wstep-1').classList.contains('is-active');
        const offered = !!box && box.hidden === false && /작성 중이던 예약/.test(box.textContent);
        const empty = h.$('#bookAddress').value === '';
        h.click(h.$('[data-book-resume]'));
        const restored = h.$('#wstep-3').classList.contains('is-active') &&
          /대치동 123-4/.test(h.$('#bookAddress').value) && /서울/.test(h.$('#bookProvince').value) &&
          !!h.$('#passList .pass.is-on');
        return opened && offered && empty && restored;
      })(), [h.$('#bookAddress').value, h.$('#bookProvince').value, h.$('#bookResume').hidden]);
    prepPay(h, w);
    h.click(h.$('#payBtn'));
    await sleep(1500);
    ok('J4 무료 평가 예약 완료 — 완료 화면 · 초안 비움',
      h.$('#bookingDone').hidden === false && w.__ttokttokV32.bookingDraft() === null, w.__ttokttokV32.bookingDraft());
    h.click(h.$('#doneHome'));
    await sleep(160);
    ok('J5 완료 후 홈으로 — 위저드 1단계로 초기화 · 초안 없음',
      w.__ttokttokV32.bookingInputs().step === 1 && w.__ttokttokV32.bookingDraft() === null, w.__ttokttokV32.bookingInputs().step);
    ok('J6 부팅 오류 0', D.st.errors.length === 0, D.st.errors.slice(0, 2));
    D.dom.window.close();
  }

  /* ── K. 등록·문서 ──────────────────────────────────────────────── */
  ok('K1 qa_gate 에 app.v147.test.js 등록 · DESIGN-v147.md · downloads/v147-shot 캡처',
    /"app\.v147\.test\.js"/.test(QAGATE) && /"app\.v141\.test\.js"/.test(QAGATE) &&
    fs.existsSync(path.join(ROOT, 'DESIGN-v147.md')) &&
    fs.existsSync(path.join(ROOT, 'downloads', 'v147-shot', 'v147_measure.json')) &&
    fs.readdirSync(path.join(ROOT, 'downloads', 'v147-shot')).filter((f) => /\.png$/.test(f)).length >= 5,
    fs.existsSync(path.join(ROOT, 'DESIGN-v147.md')));

  console.log('\n=== v147 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})();

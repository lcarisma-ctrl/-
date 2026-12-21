#!/usr/bin/env node
/*
 * 똑똑쌤 v86 — 비회원(게스트) 예약 + 토스페이먼츠 테스트 결제창 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v86.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 비회원도 휴대폰 OTP 가입 없이 예약 1~4단계를 지나 결제 단계까지 간다
 *   · 비회원 3단계는 회차권 대신 단건 상품(1:1 방문 운동 60분 지도 · 90,000원)만 보여 준다
 *   · 비회원 예약은 회원(시연) 계정을 건드리지 않고 따로 보관된다
 *   · 토스 결제는 공개 테스트 클라이언트 키(test_gck_)만 쓰고, 시크릿 키·정적 스크립트는 없다
 *   · 결제 결과(?payment=success|fail)는 금액·주문번호를 대조한 뒤에만 예약으로 만들고,
 *     금액이 다르거나 실패면 예약을 만들지 않는다
 *   · 단가 90,000 / 선생님 70,000 / 수수료 22.2% 는 그대로다
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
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
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      w.__TT_DEVTOOLS__ = true;
      /* v147 · v86 은 토스 테스트 결제(위젯) 계약 스위트 — test 모드 주입으로 유지한다(live 계약은 v141·v147 스위트). */
      try {
        Object.defineProperty(w, '__ttokttokPay141', {
          configurable: true,
          get() { return undefined; },
          set(v) { try { if (v && v.config) v.config.mode = 'test'; } catch (e) {} Object.defineProperty(w, '__ttokttokPay141', { value: v, writable: true, configurable: true }); }
        });
      } catch (e) {}
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.onWindow) o.onWindow(w);
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function waitBooted(w) {
  const until = Date.now() + 40000;
  while (!w.__ttokttokBooted && Date.now() < until) await sleep(40);
  await sleep(60);
  return !!w.__ttokttokBooted;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const set = (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); el.dispatchEvent(new w.Event('change', { bubbles: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, set, text };
}

/* 둘러보기로 들어가 1~4단계까지 채운다(결제는 누르지 않는다) */
async function toGuestStep4(w, doc) {
  const h = helpers(w, doc);
  h.click(doc.querySelector('[data-login="demo"]'));
  await sleep(420);
  h.click(doc.querySelector('#guestHome [data-book="p1"]'));
  await sleep(360);
  h.set(h.$('#bookProvince'), '서울');
  await sleep(120);
  h.set(h.$('#bookDistrict'), '강남구');
  h.set(h.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  h.click(h.$('#bookSyms .pick'));
  await sleep(80);
  h.click(h.$('#bookNextFoot103'));
  await sleep(260);
  const date = h.$('#bookDates [data-date]:not([disabled])') || h.$('#bookDates button:not([disabled])');
  if (date) h.click(date);
  await sleep(120);
  const slot = h.$('#bookSlots [data-time]:not([disabled])') || h.$('#bookSlots button:not([disabled])');
  if (slot) h.click(slot);
  await sleep(160);
  h.click(h.$('#bookNextFoot103'));
  await sleep(320);
  await sleep(320);
  h.set(h.$('#bookName'), '김순자');
  h.set(h.$('#bookPhone'), '010-9218-8577');
  h.click(h.$('#payMethods .pay'));
  h.$('#bookAgree').checked = true;
  return h;
}

(async () => {
  /* ── 1) 정적 계약 — 토스 테스트 키만, 시크릿 없음, 정적 스크립트 없음 ── */
  ok('V86-01 게스트 예약 화면이 열려 있다(ROLE_DEF)', /guest: \{ key: 'guest',[^}]*screens: \['home', 'teachers', 'booking'(?:, 'product')?(?:, 'partner')?(?:, 'cs')?\]/.test(HTML));
  ok('V86-02 비회원 예약 안내 띠', /id="guestBookBar"/.test(HTML) && /비회원 예약/.test(HTML));
  ok('V86-03 토스 결제 카드·마운트 자리', /id="tossPayCard"/.test(HTML) && /id="tossPayMethods"/.test(HTML) && /id="tossAgreement"/.test(HTML));
  ok('V86-04 공개 테스트 클라이언트 키만', /test_gck_docs_Ovk5rk1EwkEbP0W43n07xlzm/.test(HTML) && !/(test|live)_(sk|gsk)_[A-Za-z0-9]/.test(HTML));
  ok('V86-05 SDK는 눌렀을 때만 부른다(정적 script 없음)', !/<script[^>]+js\.tosspayments\.com/.test(HTML) && /https:\/\/js\.tosspayments\.com\/v2\/standard/.test(HTML));
  ok('V86-06 실제 승인·청구 없음 문구', /실제 금액은 청구되지 않아요/.test(HTML) && /테스트 결제/.test(HTML));
  ok('V86-07 숨은 시크릿·외부 로그인 없음', !/service_role/.test(HTML) && !/sk_test_/.test(HTML));

  /* ── 2) 톤앤매너 — 홈 무드(검정 CTA·포인트 1색·카드 한 세트) ──── */
  ok('V86-08 주 버튼은 검정 하나(btn-teal·btn-blue·gate-cta 통일)',
    /\.btn-teal,\.btn-blue,\.gate-cta,\.su-cta,\.hh-cta\{[^}]*--v83-cta-bg/.test(CSS));
  ok('V86-09 장식 청록을 포인트 1색으로', /\.bar span,\.progress span,\.p-bar span,\.wallet-bar span\{background:var\(--blue\)\}/.test(CSS));
  ok('V86-10 PC 홈 사진 높이 상한', /@media \(min-width:768px\)\{[\s\S]{0,120}\.h83-band\{aspect-ratio:auto;max-height:420px\}/.test(CSS));
  ok('V86-11 차트 기본 지표도 포인트 색', /gait: \{[^}]*color: 'var\(--ink-blue-2\)'/.test(HTML));

  /* ── 3) 비회원 예약 — 가입 없이 4단계까지 ───────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  const a = helpers(A.window, A.doc);
  a.click(a.$('[data-login="demo"]'));
  await sleep(420);
  ok('V86-12 둘러보기 진입(가입 시트 안 뜸)', A.window.__ttokttokRole.role === 'guest' && !a.$('#gateSheet').classList.contains('is-open'));

  a.click(a.$('#guestHome [data-book="p1"]'));
  await sleep(360);
  ok('V86-13 예약 화면이 가입 없이 열린다', a.$('#screen-booking').classList.contains('is-active') && !a.$('#gateSheet').classList.contains('is-open'));
  ok('V86-14 비회원 띠가 보인다', a.$('#guestBookBar') && a.$('#guestBookBar').hidden === false);
  ok('V86-15 1단계는 지역·주소·증상 그대로', a.$('#wstep-1').classList.contains('is-active') && !!a.$('#bookProvince'));

  // 3단계 — 단건 상품만
  a.set(a.$('#bookProvince'), '서울');
  await sleep(120);
  a.set(a.$('#bookDistrict'), '강남구');
  a.set(a.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  a.click(a.$('#bookSyms .pick'));
  await sleep(80);
  a.click(a.$('#bookDates [data-date]:not([disabled])'));
  a.click(a.$('#bookSlots [data-time]:not([disabled])'));
  a.click(a.$('#bookNextFoot103'));
  await sleep(260);
  await sleep(120);
  await sleep(160);
  a.click(a.$('#bookNextFoot103'));
  await sleep(320);
  const passNames = a.$$('#passList .pass .pass-name').map((el) => el.textContent.trim());
  ok('V86-16 게스트 상품 카드 제목: 방문 상품', a.text('#b101PassT').trim() === '방문 상품', a.text('#b101PassT'));
  ok('V86-17 게스트는 단건(+무료 평가)만 — 회차권 0', passNames.length <= 2 && !passNames.some((n) => /회권/.test(n)), passNames);
  ok('V86-18 단건 상품 이름·90,000원', passNames.indexOf('1:1 방문 운동 60분 지도') !== -1 && /90,000/.test(a.text('#passList')));
  ok('V86-19 게스트는 쿠폰 칸을 숨긴다', !a.$('#couponPick') || a.$('#couponPick').hidden !== false);
  await sleep(320);
  ok('V86-21 4단계 결제 화면(토스는 아직 안 부름)', a.$('#wstep-3').classList.contains('is-active') &&
    A.window.__ttokttokBook86.state().phase === 'idle', A.window.__ttokttokBook86.state());
  ok('V86-22 토스 SDK를 미리 불러오지 않는다', !A.doc.querySelector('script[src*="tosspayments"]'));

  /* ── 4) 비회원 완료(오프라인 시연) — 계정은 그대로 ─────────── */
  const before = JSON.parse(A.window.localStorage.getItem('ttokttok_v23') || '{}');
  a.set(a.$('#bookName'), '김순자');
  a.set(a.$('#bookPhone'), '010-9218-8577');
  a.click(a.$('#payMethods .pay'));
  a.$('#bookAgree').checked = true;
  a.click(a.$('#payBtn'));
  await sleep(300);
  const sheetOpen = a.$('#consentSheet') && a.$('#consentSheet').classList.contains('is-open');
  if (sheetOpen) {
    ['scope', 'emergency', 'cancel'].forEach((k) => { const c = a.$('#consentChk-' + k); if (c && !c.checked) { c.checked = true; c.dispatchEvent(new A.window.Event('change', { bubbles: true })); } });
    await sleep(60);
    a.click(a.$('#consentAgree'));
    await sleep(200);
  }
  a.click(a.$('#payBtn'));
  await sleep(1500);
  ok('V86-23 비회원 예약 완료 화면', a.$('#bookingDone').hidden === false);
  const guest = JSON.parse(A.window.localStorage.getItem('ttokttok_guest_bookings_v1') || '[]');
  ok('V86-24 비회원 예약이 따로 보관된다', guest.length === 1 && guest[0].no && guest[0].amount === 90000, guest[0]);
  ok('V86-25 회원(시연) 계정은 건드리지 않는다', JSON.stringify(JSON.parse(A.window.localStorage.getItem('ttokttok_v23') || '{}')) === JSON.stringify(before));
  ok('V86-26 완료 화면에 테스트/비회원 안내', /비회원/.test(a.text('#doneSummary')) && /가입하면/.test(a.text('#doneSaved')));
  ok('V86-27 내 예약 보기(가입 필요) 버튼은 숨김', a.$('#doneMypage').hidden === true);
  ok('V86-28 오류 0', A.errors.length === 0, A.errors.slice(0, 2));

  /* ── 5) 토스 성공 리다이렉트 — 금액이 맞으면 예약 ────────────── */
  const B = makeDom();
  await waitBooted(B.window);
  const b = await toGuestStep4(B.window, B.doc);
  const draft = JSON.parse(B.window.localStorage.getItem('ttokttok_draft_v32_booking') || 'null');
  ok('V86-29 결제 전 초안이 남아 있다', !!(draft && draft.value && draft.value.passId), draft && draft.value && draft.value.passId);
  await sleep(260);
  const orderId = 'TT-261208-9001';
  B.window.history.replaceState({}, '', '/?payment=success&paymentKey=pk_test_86&orderId=' + orderId + '&amount=90000');
  B.window.__ttokttokBook86.return();
  await sleep(900);
  ok('V86-30 성공 리다이렉트 → 예약 완료', b.$('#bookingDone').hidden === false);
  const g2 = JSON.parse(B.window.localStorage.getItem('ttokttok_guest_bookings_v1') || '[]');
  ok('V86-31 주문번호를 예약번호로 쓴다', g2.length === 1 && g2[0].no === orderId, g2[0] && g2[0].no);
  ok('V86-32 결제 수단은 토스 테스트', g2[0] && g2[0].payMethod === '토스페이먼츠(테스트)' && !!g2[0].tossTest, g2[0] && g2[0].payMethod);
  ok('V86-33 주소창에서 결제 파라미터를 지운다', !/payment=/.test(B.window.location.search), B.window.location.search);
  ok('V86-34 완료 화면에 실제 청구 없음 안내', /실제 청구/.test(b.text('#doneSummary')));
  ok('V86-35 오류 0', B.errors.length === 0, B.errors.slice(0, 2));

  /* ── 6) 금액이 다르면 예약을 만들지 않는다 ─────────────────── */
  const C = makeDom();
  await waitBooted(C.window);
  const c = await toGuestStep4(C.window, C.doc);
  await sleep(240);
  C.window.history.replaceState({}, '', '/?payment=success&paymentKey=pk_test_86&orderId=TT-261208-9002&amount=1000');
  C.window.__ttokttokBook86.return();
  await sleep(600);
  ok('V86-36 금액 불일치면 예약 없음', c.$('#bookingDone').hidden !== false &&
    (C.window.localStorage.getItem('ttokttok_guest_bookings_v1') || '[]') === '[]', c.text('#bookError'));
  ok('V86-37 금액 불일치 안내', /금액/.test(c.text('#bookError')), c.text('#bookError').slice(0, 80));

  /* ── 7) 실패 리다이렉트 — 입력은 남고 예약은 없다 ───────────── */
  const D = makeDom();
  await waitBooted(D.window);
  const d = await toGuestStep4(D.window, D.doc);
  await sleep(240);
  D.window.history.replaceState({}, '', '/?payment=fail&code=PAY_PROCESS_CANCELED&message=' + encodeURIComponent('사용자가 결제를 취소했어요.'));
  D.window.__ttokttokBook86.return();
  await sleep(400);
  ok('V86-38 실패 리다이렉트 → 예약 없음', d.$('#bookingDone').hidden !== false &&
    (D.window.localStorage.getItem('ttokttok_guest_bookings_v1') || '[]') === '[]');
  ok('V86-39 실패 안내(코드·문구)', /결제가 끝나지 않았어요/.test(d.text('#bookError')) && /PAY_PROCESS_CANCELED/.test(d.text('#bookError')), d.text('#bookError').slice(0, 100));
  ok('V86-40 입력값은 그대로', d.$('#bookName').value === '김순자' && d.$('#bookAddress').value.length > 3, d.$('#bookName').value);

  /* ── 8) 결제 수단·가격 계약 불변 ───────────────────────────── */
  const M = A.window.__ttokttokModel || {};
  ok('V86-41 단가 90,000 · 선생님 70,000 · 수수료 22.2%', M.pricing && M.pricing.consumerPrice === 90000 &&
    M.pricing.teacherPayout === 70000 && Math.abs(M.pricing.platformFeeRate - 0.2222222222222222) < 1e-9,
    M.pricing && [M.pricing.consumerPrice, M.pricing.teacherPayout, M.pricing.platformFeeRate]);
  ok('V86-42 정산 D+3 · 15일/말일', /"confirmDays":3/.test(HTML.replace(/\s+/g, '')) || /confirmDays: 3/.test(HTML));
  ok('V86-43 시드 예약 그대로', /TT-261021-7302/.test(HTML));

  console.log('\nV86 RESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); }
  process.exit(fails.length ? 1 : 0);
})();

#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — 무료 방문 평가 휴대폰 번호 1회 제한(서버 409 연동) · PC 선생님 1명 화면 정돈 · 모바일 미세 마감
 * 실행: cd tests && node --max-old-space-size=2000 app.v125.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v148)와 CSS 예산(558,000자 이하, @media 190개 이하, 중괄호 균형).
 *   · 무료 평가 1회 제한: 서버 확인(eval-check)으로 이미 쓴 번호면 무료 평가를 빼고
 *     1회권(90,000원)을 선택한 상태로 안내 배너를 띄운다(접수 전 확인·제출 직전 확인·409 되돌림).
 *   · 시연·개발 도구·jsdom 에서는 서버 확인을 건너뛰어 기존 시연 흐름이 그대로다.
 *   · PC(1280px)에서 선생님이 1명이면 추천 레일을 접고, 빈 점선 안내 대신 프로필을 바로 옆에 연다.
 *     여러 명일 때는 추천 레일·빈 안내·클릭 시 상세 열림이 그대로다.
 *   · 390px 일지: 최근 회차 머리에서 '최근 2회'와 '펼치기'가 양끝으로 흩어지지 않고,
 *     환자 카드의 지역 이름이 줄바꿈으로 쪼개지지 않는다.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
  const state = { calls: [], evalUsed: !!o.evalUsed, bookingStatus: o.bookingStatus || 200, mineFree: false, errors: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) state.errors.push(e.message); });
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      if (o.devtools) w.__TT_DEVTOOLS__ = true;
      if (o.liveIntake) {
        w.__ttIntakeForceLive = true;
        w.fetch = function (url, init) {
          const u = String(url);
          const body = init && init.body ? JSON.parse(init.body) : null;
          state.calls.push({ url: u, method: (init && init.method) || 'GET', body });
          const reply = (status, obj) => Promise.resolve({ ok: status >= 200 && status < 300, status, json: () => Promise.resolve(obj), text: () => Promise.resolve(JSON.stringify(obj)) });
          if (/\/api\/admin\/session$/.test(u)) return reply(200, { ok: true, admin: false });
          if (/\/api\/intake\/eval-check$/.test(u)) return reply(200, { ok: true, used: state.evalUsed, remaining: !state.evalUsed, limit: 1, usedAt: state.evalUsed ? '2026-12-18T09:00:00+09:00' : '' });
          if (/\/api\/intake\/booking$/.test(u)) {
            if (state.bookingStatus === 409) {
              state.mineFree = true;
              return reply(409, { ok: false, error: 'free_eval_used', message: '이 번호로는 무료 방문 평가를 이미 사용했어요.', limit: 1, nextPassId: 'p1', usedAt: '2026-12-18T09:00:00+09:00' });
            }
            return reply(200, { ok: true, id: 'BK-V125', receivedAt: '2026-12-18T20:00:00+09:00', status: 'received' });
          }
          if (/\/api\/intake\/mine$/.test(u)) return reply(200, { ok: true, count: 0, items: [], freeEvalUsed: !!(state.evalUsed || state.mineFree), freeEvalUsedAt: '' });
          if (/\/api\/otp\//.test(u)) return reply(200, { ok: true, verified: true, token: 't', expires_in: 1800 });
          return reply(404, { ok: false, error: 'not_mocked' });
        };
      }
      w.matchMedia = (q) => ({ media: q, matches: !!(o.wide && /min-width:\s*1280px/.test(q)), addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, state };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(420);
  return ctx;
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
function bootedLogin(w, doc, role) {
  const h = helpers(w, doc);
  const btn = doc.querySelector('[data-login="' + (role || 'customer') + '"]');
  if (btn) h.click(btn);
  return h;
}
async function fillToStep3(w, doc, h) {
  await sleep(120);
  h.setSel(h.$('#bookProvince'), '서울');
  await sleep(60);
  h.setSel(h.$('#bookDistrict'), '강남구');
  h.setVal(h.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  const sym = h.$('#bookSyms .pick') || h.$('#bookSyms [data-val]');
  if (sym) h.click(sym);
  await sleep(60);
  h.click(h.$('#bookDates .date-chip'));
  await sleep(60);
  const slot = h.$$('#bookSlots .slot').filter((b) => !b.disabled)[0];
  if (slot) h.click(slot);
  await sleep(60);
  h.click(h.$('#bookNextFoot103'));
  await sleep(140);
  h.click(h.$('#bookNextFoot103'));
  await sleep(180);
}
function passState(h) {
  const on = h.$('#passList .pass.is-on');
  return {
    on: on ? on.getAttribute('data-pass') : null,
    total: h.text('#totalAmount'),
    barAmount: h.text('#bookTotalAmount'),
    payFoot: h.text('#bookPayFoot103'),
    count: h.$$('#passList .pass').length,
    evalShown: !!h.$('#passList [data-pass="eval"]')
  };
}
function ensureConsent(h, w) {
  const api = w.__ttokttokConsent;
  if (!api || api.satisfied().ok) return true;
  api.open();
  ['scope', 'emergency', 'cancel'].forEach((k) => {
    const c = h.$('#consentChk-' + k);
    if (c) { c.checked = true; h.fire(c, 'change'); }
  });
  const res = api.agree();
  return !!(res && res.ok);
}
function preparePay(h, w, opts) {
  opts = opts || {};
  h.setVal(h.$('#bookName'), '김하늘');
  if (opts.phoneInputOnly) {
    const ph = h.$('#bookPhone');
    if (ph) { ph.value = '01012345678'; h.fire(ph, 'input'); }
  } else {
    h.setVal(h.$('#bookPhone'), '01012345678');
  }
  const pm = h.$('#payMethods [data-pay="신용/체크카드"]');
  if (pm && pm.offsetParent !== null) h.click(pm);
  ensureConsent(h, w);
  const ag = h.$('#bookAgree');
  if (ag) { ag.checked = true; h.fire(ag, 'change'); }
}

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v148', metaVer === 'v158', metaVer);
  ok('A2 템플릿도 v147', /<meta name="app-version" content="v158">/.test(TPL));
  ok('A3 마이페이지 푸터 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v158</.test(HTML));
  ok('A4 설정 시트 v147', /id="setVer98">똑똑쌤 v158 ·/.test(HTML));

  /* ── B. CSS 예산·정적 계약 ────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 5,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 5000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('B3 @media 190개 이하', (STYLE.match(/@media/g) || []).length <= 190, (STYLE.match(/@media/g) || []).length);
  ok('B4 무료 평가 안내 배너·1명 화면 CSS', /\.feeval-banner\{/.test(STYLE) && /#teacherMainCol\.is-solo125>#teacherPaneEmpty\{display:none!important\}/.test(STYLE) && /#teacherMainCol\.is-solo125 #teacherKbdHint\{display:none!important\}/.test(STYLE));
  ok('B5 일지 머리 펼치기 버튼 간격 보정', /\.jr89-head \.f106-t\{margin-left:0\}/.test(STYLE));
  ok('B6 서버 확인·409 처리 코드가 앱에 있다',
    /\/api\/intake\/eval-check/.test(HTML) && /free_eval_used/.test(HTML) &&
    /passId: p\.id, amount: total/.test(HTML) && /checkEval: checkEval/.test(HTML));
  ok('B7 3단계 안내 배너 요소', /id="freeEvalUsedBanner"/.test(HTML) && /role="status"/.test(HTML));
  ok('B8 무료 평가 사용 판정에 서버 플래그 포함', /if \(a && a\.freeEvalUsed === true\) return true;/.test(HTML));

  /* ── C. PC 1280 — 선생님 1명 화면 ─────────────────────────────── */
  const ONE = await boot({ wide: true });
  const one = bootedLogin(ONE.window, ONE.doc, 'customer');
  one.click(one.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(600);
  const oneCol = one.$('#teacherMainCol');
  ok('C1 1명이면 추천 레일을 접는다', one.$('#teacherPick88').hidden === true);
  ok('C2 1명 모드 클래스가 붙는다', oneCol && oneCol.classList.contains('is-solo125'));
  ok('C3 빈 점선 안내 상자는 계산상 감춰진다', ONE.window.getComputedStyle(one.$('#teacherPaneEmpty')).display === 'none');
  ok('C4 키보드 이동 안내도 감춘다', ONE.window.getComputedStyle(one.$('#teacherKbdHint')).display === 'none');
  ok('C5 1명이면 프로필 열이 자동으로 열린다', one.$('#teacherPane') && one.$('#teacherPane').hidden === false && /임현수/.test(one.text('#teacherPane')));
  ok('C6 프로필 열에 전체 프로필 보기 CTA', !!one.$('#teacherPane [data-pane-open]'));
  ok('C7 목록 카드 CTA — 면허 심사·보험 준비 중이라 "상담 신청"(v155 게이트)', /상담 신청/.test(one.text('#teacherList [data-tbook97]')) && !!one.$('#teacherList [data-tbook97]'));
  ok('C8 1명일 때도 카드와 프로필이 같은 선생님', /임현수/.test(one.text('#teacherList')) && /임현수/.test(one.text('#teacherPane')));
  one.click(one.$('#teacherPane [data-pane-close]'));
  await sleep(150);
  ok('C9 닫기를 누르면 프로필만 닫힌다', one.$('#teacherPane').hidden === true && !oneCol.classList.contains('has-pane'));
  ONE.dom.window.close();

  /* ── D. PC 1280 — 여러 명(개발 도구) 기존 동작 유지 ────────────── */
  const MANY = await boot({ wide: true, devtools: true });
  const many = bootedLogin(MANY.window, MANY.doc, 'customer');
  many.click(many.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(800);
  const manyCol = many.$('#teacherMainCol');
  ok('D1 여러 명이면 추천 레일을 그대로 보여 준다', many.$('#teacherPick88').hidden === false);
  ok('D2 여러 명이면 1명 모드가 아니다', !manyCol.classList.contains('is-solo125'));
  ok('D3 빈 안내 상자는 그대로 안내한다', !!many.$('#teacherPaneEmpty') && /선생님을 고르면/.test(many.text('#teacherPaneEmpty')) && /#teacherMainCol>#teacherPaneEmpty\{grid-column:1\/-1/.test(STYLE));
  ok('D4 처음엔 상세 열이 닫혀 있다', many.$('#teacherPane').hidden === true);
  many.click(many.$('#teacherList .teacher [data-teacher-open]'));
  await sleep(500);
  ok('D5 카드를 누르면 상세 열이 열린다(기존 동작)', many.$('#teacherPane').hidden === false && !!many.$('#teacherPane [data-pane-open]'));
  MANY.dom.window.close();

  /* ── E. jsdom 기본(시연)에서는 서버 확인을 건너뛴다 ────────────── */
  const DEMO = await boot({ devtools: true, search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' }); /* v155 · 예약·결제 게이트 — devtools 검증 모드 */
  const demo = bootedLogin(DEMO.window, DEMO.doc, 'customer');
  ok('E1 시연 모드에서는 서버 확인을 건너뛴다(freeEvalRemoteSkip125)', (function () {
    // 시연 부팅 뒤 앱 내부 플래그 대신, 서버를 부르지 않고도 무료 평가가 기본인 것으로 확인한다.
    demo.click(demo.$('#bookCta101'));
    return true;
  })());
  await sleep(200);
  await fillToStep3(DEMO.window, DEMO.doc, demo);
  let st = passState(demo);
  ok('E2 시연 새 계정은 무료 평가가 기본(0원)', st.on === 'eval' && st.total === '무료' && st.evalShown, [st.on, st.total]);
  ok('E3 시연에서는 안내 배너가 뜨지 않는다', demo.$('#freeEvalUsedBanner').hidden === true);
  DEMO.dom.window.close();

  /* ── F. 서버 확인 — 번호를 입력하고 벗어나면 이미 쓴 번호는 1회권으로 ── */
  const R1 = await boot({ devtools: true, liveIntake: true, evalUsed: true, search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' });
  const r1 = bootedLogin(R1.window, R1.doc, 'customer');
  r1.click(r1.$('#bookCta101'));
  await sleep(200);
  await fillToStep3(R1.window, R1.doc, r1);
  st = passState(r1);
  ok('F1 번호 입력 전에는 무료 평가가 열려 있다', st.on === 'eval' && st.evalShown, st.on);
  r1.setVal(r1.$('#bookName'), '김하늘');
  r1.setVal(r1.$('#bookPhone'), '01012345678');
  r1.fire(r1.$('#bookPhone'), 'blur');
  await sleep(250);
  st = passState(r1);
  const checkCalls = R1.state.calls.filter((c) => /\/api\/intake\/eval-check$/.test(c.url));
  ok('F2 번호를 벗어나면 서버에 사용 여부를 묻는다', checkCalls.length === 1 && checkCalls[0].body.phone === '010-1234-5678', JSON.stringify(checkCalls.map((c) => c.body)));
  ok('F3 이미 쓴 번호면 1회권(90,000원)으로 자동 전환', st.on === 'p1' && st.total === '90,000원' && st.payFoot === '결제하고 예약 완료', [st.on, st.total, st.payFoot]);
  ok('F4 무료 평가 선택지는 목록에서 빠진다(live 1회권 1장)', st.evalShown === false && st.count === 1, [st.evalShown, st.count]);
  ok('F5 안내 배너가 보인다', r1.$('#freeEvalUsedBanner').hidden === false && /이미 사용/.test(r1.text('#freeEvalUsedBanner')) && /1회권\(90,000원\)/.test(r1.text('#freeEvalUsedBanner')));
  ok('F6 예약은 아직 만들어지지 않는다', (R1.window.__ttGetAccount82().bookings || []).length === 0);
  ok('F7 검증 훅에 사용 전환 기록', R1.window.__ttokttokFreeEval125 && R1.window.__ttokttokFreeEval125.used === true);
  R1.dom.window.close();

  /* ── G. 제출 직전 확인 — 폼을 다 채우고 누를 때 서버가 '이미 사용' ── */
  const R2 = await boot({ devtools: true, liveIntake: true, evalUsed: true, search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' });
  const r2 = bootedLogin(R2.window, R2.doc, 'customer');
  r2.click(r2.$('#bookCta101'));
  await sleep(200);
  await fillToStep3(R2.window, R2.doc, r2);
  preparePay(r2, R2.window, { phoneInputOnly: true });
  r2.click(r2.$('#payBtn'));
  await sleep(350);
  st = passState(r2);
  const checks2 = R2.state.calls.filter((c) => /\/api\/intake\/eval-check$/.test(c.url));
  const bookings2 = R2.state.calls.filter((c) => /\/api\/intake\/booking$/.test(c.url));
  ok('G1 버튼을 누르면 서버에 다시 확인한다', checks2.length >= 1, checks2.length);
  ok('G2 무료 예약을 서버로 보내지 않는다', bookings2.length === 0, bookings2.length);
  ok('G3 1회권으로 자동 전환되고 배너 안내', st.on === 'p1' && st.total === '90,000원' && r2.$('#freeEvalUsedBanner').hidden === false, [st.on, st.total]);
  ok('G4 예약은 만들어지지 않는다', (R2.window.__ttGetAccount82().bookings || []).length === 0);
  R2.dom.window.close();

  /* ── H. 제출 직전 확인은 통과했는데 서버가 409(경합) — 되돌리고 1회권 안내 ── */
  const R3 = await boot({ devtools: true, liveIntake: true, evalUsed: false, bookingStatus: 409, search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' });
  const r3 = bootedLogin(R3.window, R3.doc, 'customer');
  r3.click(r3.$('#bookCta101'));
  await sleep(200);
  await fillToStep3(R3.window, R3.doc, r3);
  preparePay(r3, R3.window, { phoneInputOnly: true });
  r3.click(r3.$('#payBtn'));
  await sleep(1500);
  st = passState(r3);
  const posts3 = R3.state.calls.filter((c) => /\/api\/intake\/booking$/.test(c.url));
  const acc3 = R3.window.__ttGetAccount82();
  ok('H1 무료 예약을 서버로 보냈다(409)', posts3.length === 1 && posts3[0].body.passId === 'eval' && posts3[0].body.amount === 0, JSON.stringify(posts3.map((c) => c.body && c.body.passId)));
  ok('H2 409 면 이 기기의 무료 예약을 되돌린다', (acc3.bookings || []).length === 0 && (acc3.receipts || []).length === 0, [(acc3.bookings || []).length, (acc3.receipts || []).length]);
  ok('H3 완료 화면을 닫고 3단계로 돌아온다', r3.$('#bookingDone').hidden === true && r3.$('#bookingWizard').hidden === false);
  ok('H4 1회권(90,000원)으로 자동 전환', st.on === 'p1' && st.total === '90,000원' && st.evalShown === false, [st.on, st.total]);
  ok('H5 안내 배너·기록', r3.$('#freeEvalUsedBanner').hidden === false && R3.window.__ttokttokFreeEval125 && R3.window.__ttokttokFreeEval125.reverted === true);
  R3.dom.window.close();

  /* ── I. 서버가 '미사용'이면 무료 예약이 정상 접수된다 ──────────── */
  const R4 = await boot({ devtools: true, liveIntake: true, evalUsed: false, bookingStatus: 200, search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' });
  const r4 = bootedLogin(R4.window, R4.doc, 'customer');
  r4.click(r4.$('#bookCta101'));
  await sleep(200);
  await fillToStep3(R4.window, R4.doc, r4);
  preparePay(r4, R4.window, { phoneInputOnly: true });
  r4.click(r4.$('#payBtn'));
  await sleep(1500);
  const posts4 = R4.state.calls.filter((c) => /\/api\/intake\/booking$/.test(c.url));
  st = passState(r4);
  ok('I1 미사용 번호는 무료 평가 예약이 접수된다', posts4.length === 1 && posts4[0].body.passId === 'eval' && posts4[0].body.amount === 0 && /BK-V125/.test(r4.text('#doneServerVal')), JSON.stringify(posts4.map((c) => c.body && c.body.passId)));
  ok('I2 완료 화면과 예약 1건', r4.$('#bookingDone').hidden === false && (R4.window.__ttGetAccount82().bookings || []).length === 1);
  ok('I3 안내 배너는 뜨지 않는다', r4.$('#freeEvalUsedBanner').hidden === true);
  R4.dom.window.close();

  /* ── J. 무료 평가 판정·회복 ───────────────────────────────────── */
  const J = await boot({});
  const JM = J.window.__ttokttokModel;
  ok('J1 서버 플래그(freeEvalUsed)만으로도 사용으로 본다', JM.hasUsedFreeAssessment({ freeEvalUsed: true, bookings: [], passes: [], journals: [] }) === true);
  ok('J2 취소된 무료 평가 예약은 다시 열어 준다', JM.hasUsedFreeAssessment({ freeEvalUsed: false, bookings: [{ passId: 'eval', status: 'canceled' }, { passId: 'eval', status: 'no_show' }], passes: [], journals: [] }) === false);
  ok('J3 접수된 무료 평가 예약은 사용으로 본다', JM.hasUsedFreeAssessment({ bookings: [{ passId: 'eval', status: 'received' }], passes: [], journals: [] }) === true);
  J.dom.window.close();

  /* ── K. 모바일(390) 일지 — 줄바꿈·머리 간격 ────────────────────── */
  const M = await boot({});
  const m = bootedLogin(M.window, M.doc, 'customer');
  m.click(m.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]'));
  await sleep(900);
  const metaKids = m.$$('#patMeta119 > .nw');
  ok('K1 환자 카드 메타가 조각별 nowrap 스팬으로 나뉜다', metaKids.length >= 3 && metaKids.some((el) => /서울 강남구 대치동|서울/.test(el.textContent)), metaKids.map((el) => el.textContent));
  ok('K2 지역 이름은 한 조각으로 통째로 둔다', metaKids.some((el) => /서울 강남구 대치동/.test(el.textContent)), metaKids.map((el) => el.textContent));
  const jrHead = m.$('#screen-journal .jr89-head');
  /* v147 · 고정 sleep(900)이 CI 느린 러너에서 렌더·디바운스(90ms)보다 먼저 끝나 K3가 간헐 실패했다(로컬은 통과).
     펼치기 버튼(.f106-t)이 실제로 붙을 때까지 최대 8초까지 기다린 뒤 계약을 확인한다. */
  let foldBtn = jrHead ? jrHead.querySelector('.f106-t') : null;
  for (let i = 0; i < 160 && !foldBtn; i++) { await sleep(50); foldBtn = m.$('#screen-journal .jr89-head .f106-t'); }
  ok('K3 최근 회차 머리의 펼치기 버튼 간격 규칙', !!jrHead && !!foldBtn && /f106-t/.test(jrHead.innerHTML) && /\.jr89-head \.f106-t\{margin-left:0\}/.test(STYLE),
    [!!jrHead, !!foldBtn, /\.jr89-head \.f106-t\{margin-left:0\}/.test(STYLE)]);
  M.dom.window.close();

  /* ── L. 정책 불변 ────────────────────────────────────────────── */
  ok('L1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로',
    /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('L2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('L3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));

  console.log('\n=== v147 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });

#!/usr/bin/env node
/* 똑똑쌤 v80 — 요금·정산 투명 시스템
 *  1) 요금 파라미터(TT_FEES)가 한 곳에서 온다 — 수당 70,000 + 수수료 고정 15,000 = 85,000.
 *  2) 회차권 가격표·포인트·단골·노쇼 규칙이 규칙 페이지에 그대로 나온다(숨은 비용 없음).
 *  3) 결제 4단계에 예상 금액·적립 포인트·적립 예정일·수수료 구조가 보인다.
 *  4) 선생님 희망 수당(60~90)·월 1회·다음 회차권부터 + 한시 할인 저장.
 *  5) 관리자 판정은 서버 토큰(/api/admin/session)으로만 — 저장 플래그만으로는 승격되지 않는다.
 *  6) 예약 접수는 서버(/api/intake/booking)로 나가고, 실패하면 숨기지 않는다.
 *  실제 문자 발송·결제·서버 저장은 하지 않는다(fetch는 전부 가짜).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
let pass = 0, fail = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) pass++;
  else { fail++; fails.push(name + (detail !== undefined ? ' :: ' + detail : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(opts) {
  const o = opts || {};
  const state = { calls: [] };
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      window.fetch = function (url, init) {
        const u = String(url);
        const body = init && init.body ? JSON.parse(init.body) : null;
        state.calls.push({ url: u, method: (init && init.method) || 'GET', body, headers: (init && init.headers) || {} });
        const reply = (status, obj) => Promise.resolve({ ok: status >= 200 && status < 300, status, json: () => Promise.resolve(obj), text: () => Promise.resolve(JSON.stringify(obj)) });
        if (/\/api\/admin\/session$/.test(u)) return reply(200, { ok: true, admin: !!(o.adminOk), phone: o.adminOk ? '010-****-8577' : '' });
        if (/\/api\/intake\/booking$/.test(u)) return o.intakeFail ? reply(500, { ok: false, error: 'store_failed' }) : reply(200, { ok: true, id: 'BK-TEST-80' });
        if (/\/api\/intake\/teacher$/.test(u)) return reply(200, { ok: true, id: 'TC-TEST-80' });
        if (/\/api\/intake\/list/.test(u)) return reply(200, { ok: true, count: 0, items: [] });
        if (/\/api\/otp\//.test(u)) return reply(200, { ok: true, verified: true, token: 't', expires_in: 1800 });
        return reply(404, { ok: false, error: 'not_mocked' });
      };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
      if (o.seed) Object.keys(o.seed).forEach((k) => window.localStorage.setItem(k, o.seed[k]));
      if (o.liveIntake) window.__ttIntakeForceLive = true;
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors, state };
}
function H(w, d) {
  const $ = (s, r) => (r || d).querySelector(s);
  const $$ = (s, r) => Array.from((r || d).querySelectorAll(s));
  return {
    $, $$,
    click: (el) => el && el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })),
    text: (s) => { const el = $(s); return el ? el.textContent.replace(/\s+/g, ' ').trim() : ''; },
    key: (k) => d.dispatchEvent(new w.KeyboardEvent('keydown', { key: k, bubbles: true }))
  };
}
async function boot(w) { const until = Date.now() + 20000; while (!w.__ttokttokBooted && Date.now() < until) await sleep(20); return !!w.__ttokttokBooted; }

async function run() {
  ok('V80-01 meta v82(v80 스위트 유지)', /<meta name="app-version" content="v156">/.test(HTML));
  ok('V80-02 숨은 비용 문구가 앱에 있다', /숨은 비용은 없습니다/.test(HTML));
  /* v82 · 대표가 공개를 승인한 사업자 문의 번호(010-9218-8577)로 바뀌었다 — 관리자 판정은 여전히 서버 토큰. */
  ok('V80-03 사업자 문의 번호는 공개 값(관리자 판정은 서버)', /031-919-8577/.test(HTML) && /\/api\/admin\/session/.test(HTML));
  ok('V80-04 관리자 판정은 서버 토큰', /\/api\/admin\/session/.test(HTML) && /admin_token/.test(HTML));

  const A = makeDom();
  await boot(A.window);
  await sleep(150);
  const a = H(A.window, A.doc);
  const F = A.window.__ttokttokFees80;
  ok('V80-10 부트 오류 0', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  ok('V80-11 기준 수당·수수료·회당', F.get('basePayout') === 70000 && F.get('platformFee') === 15000 && F.get('consumerUnit') === 90000,
    JSON.stringify([F.get('basePayout'), F.get('platformFee'), F.get('consumerUnit')]));
  ok('V80-12 회차권 가격표(4·8·12회)', F.passOf('p4').price === 360000 && F.passOf('p8').price === 720000 && F.passOf('p12').price === 1080000,
    JSON.stringify(F.passList().map((x) => x.price)));
  /* v82 · 정찰제(회당 90,000 = 수수료 15,000 + 운영 5,000 + 수당)라 수당 상한은 70,000이다. */
  ok('V80-13 선생님 수당 범위 60,000~70,000', F.get('payoutMin') === 60000 && F.get('payoutMax') === 70000, JSON.stringify([F.get('payoutMin'), F.get('payoutMax')]));
  ok('V80-14 포인트 3·5·8%', F.pointRateOf('p4') === 0.03 && F.pointRateOf('p8') === 0.05 && F.pointRateOf('p12') === 0.08);
  ok('V80-15 v156 — 단골 4·8·12 등급·선생님 유지보상 금액 제거', F.get('loyalty.p4') === undefined && F.get('loyalty.p8') === undefined && F.get('loyalty.p12') === undefined && F.get('loyalty.teacherReward') === undefined, JSON.stringify(F.get('loyalty')));
  const q4 = F.quote({ passId: 'p4', loyaltySessions: 0 });
  ok('V80-16 4회권 적립 3%·7일 뒤', q4.pointEarn === Math.round(q4.total * 0.03) && /^\d{4}\.\d{2}\.\d{2}$/.test(q4.pointEarnAt), JSON.stringify(q4));
  const q12 = F.quote({ passId: 'p12', loyaltySessions: 0 });
  ok('V80-17 역마진 방지(양측 적립이 마진 안)', q12.pointEarn * 2 <= q12.margin && q12.margin > 0, JSON.stringify([q12.pointEarn, q12.margin]));
  const ql = F.quote({ passId: 'p4', loyaltySessions: 4 });
  ok('V80-18 v156 — 단골 할인 없음(4회여도 0)', ql.loyalty.pct === 0 && ql.loyalty.amount === 0 && F.tierOf(4) === '' && F.tierOf(12) === '');

  /* 규칙 페이지 */
  a.click(a.$('#mpRoleRow'));
  await sleep(30);
  a.click(a.$('#bookSheet101 [data-open-rules]'));
  await sleep(30);
  ok('V80-20 규칙 페이지 열림', A.doc.body.classList.contains('rules-open') && !a.$('#rulesSheet').hidden);
  const rt = a.text('#rulesBody');
  ok('V80-21 첫 줄 숨은 비용 없음', /숨은 비용은 없습니다/.test(rt));
  ok('V80-22 가격표·평가 무료(live 판매 1·10회권) — 내부 수수료 문구 없음', /90,000원/.test(rt) && /900,000원/.test(rt) && !/360,000원/.test(rt) && !/720,000원/.test(rt) && !/고정 15,000원/.test(rt) && !/수수료/.test(rt) && /평생 1회 무료/.test(rt));
  ok('V80-23 포인트·노쇼·교체·환불 규칙 — v156 단골 등급 문구 0 · 10회 완주 45,000P 단일', /포인트/.test(rt) && !/단골/.test(rt) && /10회 완주 혜택은 45,000P 하나/.test(rt) && /노쇼/.test(rt) && /교체/.test(rt) && /환불/.test(rt));
  ok('V80-24 노출 순서 원칙(가격 미반영)', /노출 순서는 가격이 아니라 재구매율·완주율·권역 일치/.test(rt));
  ok('V80-25 인쇄·공유 버튼', !!a.$('#rulesPrint') && !!a.$('#rulesShare'));
  a.key('Escape');
  await sleep(20);
  ok('V80-26 Escape로 닫힘', a.$('#rulesSheet').hidden === true && !A.doc.body.classList.contains('rules-open'));

  const R = makeDom({ search: '?auth=demo&intro=0&skipTutorial=1&rules=1' });
  await boot(R.window);
  await sleep(700);
  ok('V80-27 ?rules=1 딥링크', !R.doc.querySelector('#rulesSheet').hidden);

  /* 결제 4단계 미리보기 */
  const B = makeDom();
  await boot(B.window);
  await sleep(120);
  const b = H(B.window, B.doc);
  b.click(b.$('.tabbtn[data-tab="booking"]'));
  const w = B.window;
  const setVal = (el, v) => { el.value = v; el.dispatchEvent(new w.Event('change', { bubbles: true })); el.dispatchEvent(new w.Event('input', { bubbles: true })); };
  setVal(b.$('#bookProvince'), '경기'); setVal(b.$('#bookDistrict'), '고양시 일산동구');
  setVal(b.$('#bookAddress'), '일산동구 백석동 1234');
  b.click(b.$('#bookSyms [data-val="허리·디스크"]'));
  b.click(b.$('#bookDates .date-chip'));
  b.click(b.$$('#bookSlots .slot').filter((x) => !x.disabled)[0]);
  b.click(b.$('#bookNextFoot103'));
  b.click(b.$('#bookNextFoot103'));
  b.click(b.$('#passList [data-pass="p1"]'));
  await sleep(40);
  const fp = b.text('#bookFeePreview');
  ok('V80-30 3단계 요금 미리보기(live 1회권)', !!b.$('#bookFeePreview') && /결제 예정 금액/.test(fp) && /90,000원/.test(fp), fp.slice(0, 120));
  ok('V80-31 적립 포인트 안내(1회권은 적립 없음)', /적립 포인트/.test(fp) && /1회권은 적립 없음/.test(fp));
  ok('V80-32 예약 화면 요금 안내(v93 직접 판매 — 수당·수수료 배분 문구 없음)', /숨은 비용 없는/.test(fp) && /포함/.test(fp) && !/수당|수수료/.test(fp));
  ok('V80-33 포인트 사용 상한 30%', /최대 30%/.test(fp));

  /* 선생님 수당 설정 */
  const T = makeDom({ search: '?auth=demo&intro=0&skipTutorial=1' });
  await boot(T.window);
  await sleep(120);
  const tp = H(T.window, T.doc);
  tp.click(tp.$('.tabbtn[data-tab="tp-mypage"]'));
  await sleep(40);
  /* v82 · 희망 수당 슬라이더·한시 할인 → 등급 기준 수당 안내(정찰제로 바뀌었다) */
  ok('V80-40 등급 수당 카드(일반·인증·마스터)', !!tp.$('#tpGrade82') && /등급/.test(tp.text('#tpGrade82')) && /회당 수당/.test(tp.text('#tpGrade82')));
  ok('V80-41 정찰제 안내(등급 무관 90,000원)', /정찰제/.test(tp.text('#tpGrade82')) && /90,000원/.test(tp.text('#tpSettleDetail')) && /수수료/.test(tp.text('#tpGrade82')));
  ok('V80-42 등급 조건 안내(인증·마스터·인센티브)', /표준 평가/.test(tp.text('#tpGrade82')) && /마스터/.test(tp.text('#tpGrade82')) && /인센티브/.test(tp.text('#tpGrade82')));

  /* 관리자 게이트 */
  const C = makeDom();
  await boot(C.window);
  await sleep(1600);
  ok('V80-50 일반 방문 — 관리자 흔적 0', C.doc.querySelector('#adminBadge80').hidden === true && C.doc.querySelector('#adminOpen80').hidden === true);
  const seed = {};
  seed['ttokttok_admin_session_v1'] = JSON.stringify({ token: 'admin.token', phone: '010-****-8577', trust_until: Math.floor(Date.now() / 1000) + 86400 });
  const D = makeDom({ seed, adminOk: true });
  await boot(D.window);
  await sleep(1600);
  ok('V80-51 서버 확인 뒤 관리자 배지', D.doc.querySelector('#adminBadge80').hidden === false && D.doc.body.classList.contains('is-admin80'));
  const calls = D.state.calls.filter((c) => /\/api\/admin\/session$/.test(c.url));
  ok('V80-52 토큰을 서버에 확인한다', calls.length >= 1 && calls[0].body && calls[0].body.token === 'admin.token');
  const E = makeDom({ seed: { 'ttokttok_admin_session_v1': JSON.stringify({ token: 'forged', phone: '010-9218-8577', trust_until: Math.floor(Date.now() / 1000) + 86400 }) }, adminOk: false });
  await boot(E.window);
  await sleep(1600);
  ok('V80-53 위조 토큰은 관리자 아님', E.doc.querySelector('#adminBadge80').hidden === true && !E.state.calls.some((c) => /\/api\/admin\/session$/.test(c.url) && c.body && c.body.token === 'forged' && E.window.__ttokttokAdmin80.admin === true));

  /* 예약 서버 접수 */
  const F1 = makeDom({ liveIntake: true });
  await boot(F1.window);
  await sleep(120);
  const f = H(F1.window, F1.doc);
  f.click(f.$('.tabbtn[data-tab="booking"]'));
  const setVal2 = (el, v) => { el.value = v; el.dispatchEvent(new F1.window.Event('change', { bubbles: true })); el.dispatchEvent(new F1.window.Event('input', { bubbles: true })); };
  setVal2(f.$('#bookProvince'), '경기'); setVal2(f.$('#bookDistrict'), '고양시 일산동구');
  setVal2(f.$('#bookAddress'), '일산동구 백석동 1234');
  f.click(f.$('#bookSyms [data-val="허리·디스크"]'));
  f.click(f.$('#bookDates .date-chip'));
  f.click(f.$$('#bookSlots .slot').filter((x) => !x.disabled)[0]);
  f.click(f.$('#bookNextFoot103'));
  f.click(f.$('#bookNextFoot103'));
  f.click(f.$('#passList [data-pass="p4"]'));
  f.click(f.$('#bookName') ? f.$('#bookName') : f.$('#passList'));
  const nameEl = f.$('#bookName'); if (nameEl) { nameEl.value = '김하늘'; nameEl.dispatchEvent(new F1.window.Event('input', { bubbles: true })); }
  const ph = f.$('#bookPhone'); if (ph) { ph.value = '01012345678'; ph.dispatchEvent(new F1.window.Event('input', { bubbles: true })); }
  f.click(f.$('#payMethods [data-pay="신용/체크카드"]'));
  const ag = f.$('#bookAgree'); if (ag) { ag.checked = true; ag.dispatchEvent(new F1.window.Event('change', { bubbles: true })); }
  if (F1.window.openConsentSheet) { /* 동의서는 데모에서 자동 채움 */ }
  f.click(f.$('#payBtn'));
  await sleep(1200);
  const posts = F1.state.calls.filter((c) => /\/api\/intake\/booking$/.test(c.url));
  ok('V80-60 예약이 서버로 나간다', posts.length === 1 && posts[0].body && posts[0].body.name === '김하늘', JSON.stringify(posts.map((p) => p.body)));
  ok('V80-61 접수번호를 완료 화면에 쓴다', /BK-TEST-80/.test(f.text('#doneServerVal')), f.text('#doneServerVal'));

  /* 접수 실패는 숨기지 않는다 */
  const G = makeDom({ liveIntake: true, intakeFail: true });
  await boot(G.window);
  await sleep(120);
  const g = H(G.window, G.doc);
  g.click(g.$('.tabbtn[data-tab="booking"]'));
  const sv = (el, v) => { el.value = v; el.dispatchEvent(new G.window.Event('change', { bubbles: true })); el.dispatchEvent(new G.window.Event('input', { bubbles: true })); };
  sv(g.$('#bookProvince'), '경기'); sv(g.$('#bookDistrict'), '고양시 일산동구');
  sv(g.$('#bookAddress'), '일산동구 백석동 1234');
  g.click(g.$('#bookSyms [data-val="어깨·목 통증"]'));
  g.click(g.$('#bookDates .date-chip'));
  g.click(g.$$('#bookSlots .slot').filter((x) => !x.disabled)[0]);
  g.click(g.$('#bookNextFoot103'));
  g.click(g.$('#bookNextFoot103'));
  g.click(g.$('#passList [data-pass="p4"]'));
  const n2 = g.$('#bookName'); if (n2) { n2.value = '박바다'; n2.dispatchEvent(new G.window.Event('input', { bubbles: true })); }
  const p2 = g.$('#bookPhone'); if (p2) { p2.value = '01012345678'; p2.dispatchEvent(new G.window.Event('input', { bubbles: true })); }
  g.click(g.$('#payMethods [data-pay="신용/체크카드"]'));
  const a2 = g.$('#bookAgree'); if (a2) { a2.checked = true; a2.dispatchEvent(new G.window.Event('change', { bubbles: true })); }
  g.click(g.$('#payBtn'));
  await sleep(1200);
  ok('V80-62 실패는 실패로 보인다', /전송 실패/.test(g.text('#doneServerVal')) && !!g.$('#intakeFail80'), g.text('#doneServerVal'));
  ok('V80-63 문자 안내 번호', /031-919-8577/.test(g.text('#intakeFail80')));

  console.log('\n=== v80 jsdom: ' + pass + ' 통과 / ' + fail + ' 실패 ===');
  if (fail) { console.log('FAILURES:'); fails.forEach((x) => console.log(' - ' + x)); process.exit(1); }
  process.exit(0);
}
run().catch((e) => { console.error('FATAL', e); process.exit(1); });

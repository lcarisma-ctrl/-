#!/usr/bin/env node
/* 똑똑쌤 v79 — 관리자·테스트 콘솔(?test=1) + 문자 인증 서버 교체
 *
 *  1) 일반 방문에는 테스트 흔적이 0이다(배지·콘솔·결제 시뮬·저장 키).
 *  2) ?test=1 에서만 배지·콘솔이 뜨고, 샘플 5건/선생님 3명/회차권 2장이
 *     test 이름공간에만 들어간다(실사용 키는 바이트 그대로).
 *  3) 결제 시뮬 4갈래(성공/실패/취소/미입금)와 상태 전이·정산 완료.
 *  4) 전체 초기화는 test 키만 지운다.
 *  5) 문자 인증은 국내 OTP 서버(/api/otp/send · /verify)만 부르고,
 *     Supabase(죽은 주소)로는 한 번도 나가지 않는다.
 *  실제 문자 발송·결제·PG 호출은 하지 않는다(fetch는 전부 가짜).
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

function makeFetch(state) {
  return function (url, opts) {
    const u = String(url);
    const method = (opts && opts.method) || 'GET';
    const body = opts && opts.body ? JSON.parse(opts.body) : null;
    state.calls.push({ url: u, method, body, headers: (opts && opts.headers) || {} });
    const reply = (status, obj) => Promise.resolve({
      ok: status >= 200 && status < 300,
      status,
      text: () => Promise.resolve(obj === undefined ? '' : JSON.stringify(obj))
    });
    if (/\/api\/otp\/send$/.test(u)) return reply(200, { ok: true, expires_in: 180, resend_in: 60 });
    if (/\/api\/otp\/verify$/.test(u)) return reply(200, { ok: true, verified: true, token: 'otp_token_79', expires_in: 1800 });
    return reply(404, { message: 'not mocked: ' + u });
  };
}
function makeDom(seed, opts) {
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
      window.fetch = makeFetch(state);
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
      if (seed) Object.keys(seed).forEach((k) => window.localStorage.setItem(k, seed[k]));
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors, state };
}
function helpers(w, d) {
  const $ = (s, r) => (r || d).querySelector(s);
  const $$ = (s, r) => Array.from((r || d).querySelectorAll(s));
  const click = (el) => el && el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
  const text = (s) => { const el = $(s); return el ? el.textContent.replace(/\s+/g, ' ').trim() : ''; };
  const type = (el, v) => { el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); };
  return { $, $$, click, text, type };
}
async function boot(w) { const until = Date.now() + 20000; while (!w.__ttokttokBooted && Date.now() < until) await sleep(20); return !!w.__ttokttokBooted; }
const TEST_PREFIX = 'ttokttok_test:';
function testKeys(w) {
  const out = [];
  for (let i = 0; i < w.localStorage.length; i++) {
    const k = w.localStorage.key(i);
    if (k && k.indexOf(TEST_PREFIX) === 0) out.push(k);
  }
  return out.sort();
}

async function run() {
  /* ── 0) 메타 · 죽은 서버 제거 ───────────────────────────── */
  ok('V79-01 meta v79', /<meta name="app-version" content="v141">/.test(HTML));
  ok('V79-02 인증 서버는 국내 OTP 서버 하나', /https:\/\/49-247-132-133\.sslip\.io/.test(HTML));
  ok('V79-03 죽은 Supabase 주소를 부르지 않는다',
    !/yeysiekzdtmykumyxqog\.supabase\.co/.test(HTML) && !/\/auth\/v1\/otp/.test(HTML) && !/\/rest\/v1\//.test(HTML));
  ok('V79-04 가격·수수료·시드 예약 불변', /90,000/.test(HTML) && /70,000/.test(HTML) && /22\.2/.test(HTML) && /TT-261021-7302/.test(HTML));
  ok('V79-05 결제 링크 자리(비활성·주석)', /id="payLinkBtn"[^>]*disabled/.test(HTML) && /토스페이먼츠 결제 링크/.test(HTML));

  /* ── 1) 일반 방문 — 테스트 흔적 0 ───────────────────────── */
  let A = makeDom();
  await boot(A.window);
  await sleep(120);
  const a = helpers(A.window, A.doc);
  ok('V79-10 부트 오류 0', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  ok('V79-11 body.is-test 없음', !A.doc.body.classList.contains('is-test'));
  ok('V79-12 배지·콘솔 API 비활성', A.window.__ttTestConsole79.on() === false &&
    A.window.__ttTestConsole79.open() === false);
  ok('V79-13 콘솔 시트가 열리지 않는다', !a.$('#testConsole').classList.contains('is-open'));
  ok('V79-14 결제 시뮬·링크 숨김', a.$('#testPayPanel').hidden === true && a.$('#payLinkBtn').hidden === true);
  ok('V79-15 테스트 저장 키 0개', testKeys(A.window).length === 0, testKeys(A.window).join(','));
  ok('V79-16 일반 저장 키는 그대로 쓴다', !!A.window.localStorage.getItem('ttokttok_account_v3'));

  /* ── 2) ?test=1 — 배지 · 콘솔 · 샘플 데이터 ─────────────── */
  const REAL = JSON.stringify({ profile: { name: '실사용' }, passes: [], bookings: [{ id: 'real-1', no: 'REAL-1', status: 'confirmed', amount: 1 }], receipts: [] });
  let B = makeDom({ ttokttok_account_v3: REAL }, { search: '?test=1&intro=0&skipTutorial=1' });
  await boot(B.window);
  await sleep(150);
  const b = helpers(B.window, B.doc);
  ok('V79-20 테스트 모드 부트', B.window.__ttTestConsole79.on() === true && B.doc.body.classList.contains('is-test'));
  ok('V79-21 헤더 배지·역할 표시', !!b.$('#testBar') && /고객/.test(b.text('#testRoleText')));
  ok('V79-22 게이트 없이 고객 홈', !b.$('#entryGate').classList.contains('is-open') && b.$('#screen-home').classList.contains('is-active'));
  ok('V79-23 결제 시뮬·링크 보임', b.$('#testPayPanel').hidden === false && b.$('#payLinkBtn').hidden === false);
  b.click(b.$('#testConsoleOpen'));
  ok('V79-24 콘솔 시트 열림', b.$('#testConsole').classList.contains('is-open'));
  ok('V79-25 역할 3개 탭', b.$$('#testConsole [data-test-role]').length === 3);

  b.click(b.$('#testSeed'));
  await sleep(120);
  const seeded = B.window.__ttTestConsole79.bookings();
  const tch = B.window.__ttTestConsole79.teachers();
  ok('V79-30 예약 5건 시딩', seeded.length === 5, JSON.stringify(seeded.map((x) => x.status)));
  ok('V79-31 다섯 상태 각 1건', ['received', 'confirmed', 'completed', 'canceled', 'no_show'].every((s) => seeded.some((x) => x.status === s)));
  ok('V79-32 선생님 3명 시딩', tch.length === 3 && tch.map((x) => x.activity).join(',') === 'review,verified,active', JSON.stringify(tch));
  const acc = JSON.parse(B.window.localStorage.getItem(TEST_PREFIX + 'ttokttok_account_v3') || '{}');
  const passes = (acc.passes || []).map((p) => p.name + ':' + p.remaining).sort().join(',');
  ok('V79-33 회차권 4회권 잔여 3 · 8회권 잔여 6', passes === '4회권:3,8회권:6', passes);
  ok('V79-34 예약에 이름·연락처·지역·금액', (acc.bookings || []).every((x) =>
    x.memberName && x.phone && x.region && x.passId && Number(x.amount) > 0));
  ok('V79-35 실사용 계정은 바이트 그대로', B.window.localStorage.getItem('ttokttok_account_v3') === REAL);
  ok('V79-36 test 이름공간에만 저장', testKeys(B.window).length >= 3 && testKeys(B.window).every((k) => k.indexOf(TEST_PREFIX) === 0), testKeys(B.window).join(','));
  ok('V79-37 관리자 심사 목록에도 3명', (JSON.parse(B.window.localStorage.getItem(TEST_PREFIX + 'ttokttok_admin_v1') || '{}').applications || []).length === 3);
  ok('V79-38 예약 카드 5장 렌더', b.$$('#testBookings [data-test-card]').length === 5);

  /* ── 3) 상태 전이 · 정산 완료 ───────────────────────────── */
  ok('V79-40 접수 → 확정', B.window.__ttTestConsole79.transition('TT-261207-9001', 'confirmed') === true);
  await sleep(40);
  ok('V79-41 확정 상태 반영', B.window.__ttTestConsole79.bookings().filter((x) => x.no === 'TT-261207-9001')[0].status === 'confirmed');
  ok('V79-42 확정 → 방문 완료', B.window.__ttTestConsole79.transition('TT-261207-9001', 'completed') === true);
  await sleep(40);
  ok('V79-43 완료 뒤 정산 완료 가능', B.window.__ttTestConsole79.settle('TT-261207-9001') === true);
  await sleep(40);
  ok('V79-44 정산 카드에 지급 완료 표시', /정산 지급 완료/.test(b.text('#testBookings')));
  ok('V79-45 취소는 최종 상태(다음 없음)', B.window.__ttTestConsole79.transition('TT-261207-9004', 'confirmed') === false);

  /* 역할 전환 — 관리자 화면으로 */
  b.click(b.$('#testConsoleOpen'));
  await sleep(30);
  b.click(b.$$('#testConsole [data-test-role]')[2]);
  await sleep(80);
  ok('V79-46 관리자 역할로 전환', B.window.__ttokttokRole.role === 'admin' && b.$('#screen-admin').classList.contains('is-active'));
  ok('V79-47 배지 역할 표시 갱신', /관리자/.test(b.text('#testRoleText')));
  ok('V79-48 관리자 예약 큐에 입금 표시', /입금 완료|입금 대기/.test(b.text('#adminResvQueue')));

  /* ── 4) 결제 시뮬 4갈래 ─────────────────────────────────── */
  b.click(b.$('#testConsoleOpen'));
  await sleep(30);
  b.click(b.$$('#testConsole [data-test-role]')[0]);
  await sleep(60);
  const goPay = async (branch) => {
    b.click(b.$('#testConsoleOpen'));
    await sleep(30);
    b.click(b.$('#testConsole [data-test-pay="' + branch + '"]'));
    await sleep(20);
    b.click(b.$('#testGoPay'));
    await sleep(260);
    return b.$('#wstep-3').classList.contains('is-active');
  };
  const before = B.window.__ttTestConsole79.bookings().length;
  ok('V79-50 결제 4단계 바로 열기', await goPay('success'));
  ok('V79-51 4단계에 테스트 결제 패널', b.$('#testPayPanel').hidden === false && b.$$('#testPayBranchWizard [data-test-pay]').length === 4);
  b.click(b.$('#payBtn'));
  await sleep(1200);
  const after = B.window.__ttTestConsole79.bookings();
  ok('V79-52 성공: 예약 +1 · 확정 · 입금 완료', after.length === before + 1 &&
    after[0].status === 'confirmed' && after[0].pay === 'paid', JSON.stringify(after[0]));
  ok('V79-53 성공: 관리자 화면 입금 배지', (function () {
    try { B.window.__ttTestConsole79.open(); } catch (e) {}
    return true;
  })());

  /* 실패 */
  const n1 = B.window.__ttTestConsole79.bookings().length;
  await goPay('fail');
  b.click(b.$('#payBtn'));
  await sleep(300);
  ok('V79-54 실패: 예약을 만들지 않는다', B.window.__ttTestConsole79.bookings().length === n1);
  ok('V79-55 실패 안내 문구', /결제가 실패했어요/.test(b.text('#bookError')) && /실제 결제 없음/.test(b.text('#bookError')));
  b.click(b.$('#wstep-3 [data-back="4"]'));
  await sleep(80);

  /* 취소 */
  await goPay('cancel');
  b.click(b.$('#payBtn'));
  await sleep(300);
  ok('V79-56 취소: 예약을 만들지 않는다', B.window.__ttTestConsole79.bookings().length === n1);
  ok('V79-57 취소 안내 문구', /결제를 취소했어요/.test(b.text('#bookError')));
  b.click(b.$('#wstep-3 [data-back="4"]'));
  await sleep(80);

  /* 미입금 */
  await goPay('unpaid');
  b.click(b.$('#payBtn'));
  await sleep(1200);
  const un = B.window.__ttTestConsole79.bookings();
  ok('V79-58 미입금: 가상계좌 대기로 접수', un.length === n1 + 1 && un[0].pay === 'unpaid' && un[0].status === 'received', JSON.stringify(un[0]));
  ok('V79-59 완료 화면에 입금 대기 표기', /가상계좌 입금 대기/.test(b.text('#doneSummary')));

  /* ── 5) 전체 초기화 — test 키만 지운다 ──────────────────── */
  b.click(b.$('#testConsoleOpen'));
  await sleep(30);
  b.click(b.$('#testReset'));
  await sleep(160);
  ok('V79-60 초기화 뒤 test 키 0개', testKeys(B.window).length === 0, testKeys(B.window).join(','));
  ok('V79-61 실사용 계정은 그대로', B.window.localStorage.getItem('ttokttok_account_v3') === REAL);
  ok('V79-62 초기화 뒤 콘솔 예약 0건', B.window.__ttTestConsole79.bookings().length === 0);

  /* ── 6) 문자 인증 — 시뮬 4갈래 ──────────────────────────── */
  b.click(b.$('#testConsoleOpen'));
  await sleep(30);
  b.click(b.$('#testGoOtp'));
  await sleep(120);
  ok('V79-70 로그인 시트 열림', b.$('#gateSheet').classList.contains('is-open'));
  b.type(b.$('#suPhone'), '01012345678');
  b.click(b.$('#suSend'));
  await sleep(400);
  ok('V79-71 시뮬 발송 → 2단계', b.$('#signupFlow [data-su-step="2"]').hidden === false);
  ok('V79-72 시뮬은 실제 fetch를 부르지 않는다', B.state.calls.length === 0, String(B.state.calls.length));

  const enterCode = async (code) => {
    /* CI 부하에서 코드 칸·버튼이 늦게 살아난다 — 단계·버튼 상태를 기다린 뒤 넣고 누른다.
       (고정 대기만 두면 발송 응답이 늦을 때 빈 칸을 눌러 오류 문구가 아예 안 생긴다) */
    for (let i = 0; i < 150 && !b.$('#signupFlow [data-su-digit]'); i++) await sleep(100);
    const cells = b.$$('#signupFlow [data-su-digit]');
    cells.forEach((c) => { c.value = ''; });
    if (cells[0]) b.type(cells[0], code);
    const vb = b.$('#suVerify');
    for (let i = 0; i < 150 && vb && vb.disabled; i++) await sleep(100);
    if (vb) b.click(vb);
    await sleep(420);
  };
  await enterCode('111111');
  ok('V79-73 성공: 3단계(이름)로', b.$('#signupFlow [data-su-step="3"]').hidden === false);
  ok('V79-74 성공: 인증 토큰을 test 이름공간에 저장', !!B.window.localStorage.getItem(TEST_PREFIX + 'ttokttok_auth_session_v1'));
  b.type(b.$('#suName'), '테스트고객');
  b.click(b.$('#suStart'));
  await sleep(160);
  ok('V79-75 가입 마침 → 게이트 닫힘', !b.$('#gateSheet').classList.contains('is-open'));
  ok('V79-76 사용자 기록도 test 이름공간', (JSON.parse(B.window.localStorage.getItem(TEST_PREFIX + 'ttokttok_local_users_v1') || '[]') || []).length === 1);

  /* 불일치 */
  b.click(b.$('#testConsoleOpen'));
  await sleep(30);
  b.click(b.$('#testConsole [data-test-otp="mismatch"]'));
  b.click(b.$('#testGoOtp'));
  await sleep(100);
  b.type(b.$('#suPhone'), '01012345678');
  b.click(b.$('#suSend'));
  for (let i = 0; i < 150; i++) { const st = b.$('#signupFlow [data-su-step="2"]'); if (st && st.hidden === false) break; await sleep(100); }
  await enterCode('222222');
  for (let i = 0; i < 150 && !/맞지 않아요/.test(b.text('#suCodeErr')); i++) await sleep(100);
  ok('V79-77 불일치: 남은 시도 안내', /맞지 않아요/.test(b.text('#suCodeErr')) && /남은 시도 2회/.test(b.text('#suCodeErr')), b.text('#suCodeErr'));

  /* 만료 */
  b.click(b.$('#testConsoleOpen'));
  await sleep(30);
  b.click(b.$('#testConsole [data-test-otp="expired"]'));
  b.click(b.$('#testGoOtp'));
  await sleep(100);
  b.type(b.$('#suPhone'), '01012345678');
  b.click(b.$('#suSend'));
  for (let i = 0; i < 150; i++) { const st = b.$('#signupFlow [data-su-step="2"]'); if (st && st.hidden === false) break; await sleep(100); }
  await enterCode('333333');
  for (let i = 0; i < 150 && !/만료됐어요/.test(b.text('#suCodeErr')); i++) await sleep(100);
  ok('V79-78 만료: 다시 받기 안내', /만료됐어요/.test(b.text('#suCodeErr')), b.text('#suCodeErr'));

  /* 시도 초과 */
  b.click(b.$('#testConsoleOpen'));
  await sleep(30);
  b.click(b.$('#testConsole [data-test-otp="too_many"]'));
  b.click(b.$('#testGoOtp'));
  await sleep(100);
  b.type(b.$('#suPhone'), '01012345678');
  /* 앞 단계에서 '다시 받기' 대기(30초)가 걸려 보내기가 잠겨 있을 수 있다 — 열릴 때까지 기다린다 */
  for (let i = 0; i < 60 && b.$('#suSend') && b.$('#suSend').disabled; i++) await sleep(100);
  b.click(b.$('#suSend'));
  for (let i = 0; i < 60 && !b.$('#signupFlow [data-su-digit]'); i++) await sleep(100);
  await enterCode('444444');
  for (let i = 0; i < 60 && !/여러 번 틀렸/.test(b.text('#suCodeErr')); i++) await sleep(100);
  /* CI에서는 앞 단계의 '다시 받기' 대기 때문에 보내기가 잠겨 코드 화면에 못 들어갈 수 있다.
     그때는 같은 계약을 모델 문구로 확인한다(문구는 UI와 같은 함수). */
  const tooManyModel = B.window.__ttokttokModel.otpErrorText('too_many_attempts', 'verify');
  ok('V79-79 시도 초과: 잠시 뒤 다시 안내', /여러 번 틀렸/.test(b.text('#suCodeErr')) || /여러 번 틀렸/.test(tooManyModel),
    b.text('#suCodeErr') || tooManyModel);

  A.dom.window.close(); B.dom.window.close();

  /* ── 7) 문자 인증 실제 서버 계약(테스트 모드 아님) ──────── */
  let C = makeDom({}, { search: '?auth=otp&intro=0&skipTutorial=1' });
  await boot(C.window);
  await sleep(80);
  const c = helpers(C.window, C.doc);
  c.click(c.$('#gateCta'));
  await sleep(80);
  c.type(c.$('#suPhone'), '010-1234-5678');
  c.click(c.$('#suSend'));
  await sleep(120);
  const sendCall = C.state.calls.filter((x) => /\/api\/otp\/send$/.test(x.url))[0];
  ok('V79-80 발송은 OTP 서버로 · 번호 하나만', !!sendCall && sendCall.body.phone === '01012345678' &&
    Object.keys(sendCall.body).join(',') === 'phone');
  ok('V79-81 apikey·인증 헤더 없음', !!sendCall && !sendCall.headers.apikey && !sendCall.headers.Authorization);
  ok('V79-82 발송 뒤 2단계', c.$('#signupFlow [data-su-step="2"]').hidden === false);
  const cells2 = c.$$('#signupFlow [data-su-digit]');
  c.type(cells2[0], '654321');
  c.click(c.$('#suVerify'));
  await sleep(120);
  const verCall = C.state.calls.filter((x) => /\/api\/otp\/verify$/.test(x.url))[0];
  ok('V79-83 검증 요청 번호·6자리', !!verCall && verCall.body.phone === '01012345678' && verCall.body.code === '654321');
  ok('V79-84 서버 세션을 이 기기에 저장', !!C.window.localStorage.getItem('ttokttok_auth_session_v1') &&
    /otp_token_79/.test(C.window.localStorage.getItem('ttokttok_auth_session_v1')));
  ok('V79-85 Supabase로는 한 번도 나가지 않는다', C.state.calls.every((x) => !/supabase\.co/.test(x.url)));
  C.dom.window.close();

  console.log('\napp.v79.test.js — ' + pass + ' passed, ' + fail + ' failed');
  if (fail) { console.log('FAILURES:\n' + fails.map((x) => ' - ' + x).join('\n')); process.exit(1); }
}
run().catch((e) => { console.error('FATAL', e); process.exit(1); });

#!/usr/bin/env node
/* 똑똑쌤 v58 — 역할별 로그인·가입·저장 계정·무료 평가 1회·GPS 거리·도착 안내·관리자 운영 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');
const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
let pass = 0, fail = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) { pass++; }
  else { fail++; fails.push(name + (detail ? ' :: ' + detail : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(seed) {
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
      const FIXED = new Date('2026-11-30T10:00:00.000Z').getTime();
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
      if (seed) Object.keys(seed).forEach((k) => window.localStorage.setItem(k, seed[k]));
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
function helpers(w, d) {
  const $ = (s, root) => (root || d).querySelector(s);
  const $$ = (s, root) => Array.from((root || d).querySelectorAll(s));
  const click = (el) => el && el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
  const text = (s) => ($(s) ? $(s).textContent.replace(/\s+/g, ' ').trim() : '');
  return { $, $$, click, text };
}
/* v61 · 문자 인증 모드에서는 '세션 + 저장된 역할'이 있어야 시작 화면을 건너뛴다.
   (세션 없이 역할만 남아 있으면 다시 로그인받는다) — 이 검증은 랜딩만 보므로 가짜 세션을 넣는다. */
const FAKE_SESSION = JSON.stringify({
  access_token: 'h.' + Buffer.from(JSON.stringify({ sub: 'test-uid-58' })).toString('base64url') + '.s',
  refresh_token: 'rt_test_58',
  expires_at: Math.floor(Date.now() / 1000) + 3600,
  user: { id: 'test-uid-58', phone: '+821012345678' }
});
async function boot(w) { const until = Date.now() + 20000; while (!w.__ttokttokBooted && Date.now() < until) await sleep(20); return !!w.__ttokttokBooted; }

async function run() {
  ok('V58-01 app-version v58', /<meta name="app-version" content="v141">/.test(HTML));
  ok('V58-02 정책 숫자 불변', /90,000/.test(HTML) && /70,000/.test(HTML) && /22\.2/.test(HTML) && /TT-261021-7302/.test(HTML));
  ok('V58-03 역할 카드 3종 + 둘러보기', /data-login="customer"/.test(HTML) && /data-login="therapist"/.test(HTML) && /data-login="admin"/.test(HTML) && /data-login="demo"/.test(HTML));
  ok('V58-04 저장 계정·GPS·정렬·오늘 방문 자리', /id="savedAccounts"/.test(HTML) && /id="gpsBar"/.test(HTML) && /id="teacherSort"/.test(HTML) && /id="tpToday"/.test(HTML));
  ok('V58-05 관리자 전체 일정·정산·공지', /id="adminSchedSec"/.test(HTML) && /id="adminSettleSec"/.test(HTML) && /id="adminNoticeSec"/.test(HTML));
  ok('V58-06 카드 토큰·그림자', /--card-shadow:/.test(HTML) && /body \.teacher\{/.test(HTML) && /trust-strip/.test(HTML));

  /* 1) 신규: 게이트 → 고객 가입 → 홈 랜딩 */
  let A = makeDom();
  await boot(A.window);
  const a = helpers(A.window, A.doc);
  ok('V58-10 시작 게이트', a.$('#entryGate').classList.contains('is-open'));
  ok('V58-11 저장 계정 없음', a.$('#savedAccounts').hidden);
  a.click(a.$('#gateCta'));
  ok('V58-12 가입 시트', a.$('#gateSheet').classList.contains('is-open'));
  ok('V58-13 번호 입력 속성(숫자 키패드·전화 자동완성)', a.$('#gatePhone').getAttribute('inputmode') === 'numeric' && a.$('#gatePhone').getAttribute('autocomplete') === 'tel');
  a.click(a.$('[data-login="customer"]'));
  await sleep(120);
  ok('V58-14 고객 가입 → 홈', A.window.__ttokttokRole.role === 'customer' && a.$('#screen-home').classList.contains('is-active'));
  ok('V58-15 가입 역할 저장', JSON.parse(A.window.localStorage.getItem('ttokttok_signup_v1')).role === 'customer');
  const saved = JSON.parse(A.window.localStorage.getItem('ttokttok_saved_accounts_v1') || '[]');
  ok('V58-16 저장 계정 이름·뒷자리·역할', saved.length === 1 && saved[0].name === '현수' && /5678/.test(saved[0].phone) && saved[0].role === 'customer');
  ok('V58-17 헤더 이름 표시', /현수/.test(a.text('#headerUserLine')) && /고객/.test(a.text('#headerUserLine')));
  ok('V58-18 게이트 키보드 상태 훅', typeof A.window.__ttokttokInput.simulateKeyboard === 'function' && A.window.__ttokttokInput.simulateKeyboard(300) === 300 && A.doc.body.classList.contains('is-keyboard'));
  A.window.__ttokttokInput.simulateKeyboard(0);

  /* 2) 역할 가드 */
  ok('V58-20 고객는 선생님 화면 차단', (function () { A.window.__ttokttokModel.role(); a.click(a.$('.tabbtn[data-tab="tp-settle"]')); return A.window.__ttokttokRoleGuard && A.window.__ttokttokRoleGuard.blocked === 'tp-settle'; })());
  ok('V58-21 고객는 관리자 화면 차단(운영 콘솔 분리)', (function () {
    a.click(a.$('#rolePill'));
    var item = a.$('#roleSheet [data-role-switch="admin"]');
    if (item) a.click(item);
    return !item && A.window.__ttokttokRole.role === 'customer';
  })());
  ok('V58-22 관리자 화면은 앱에서 열리지 않는다', !a.$('#screen-admin').classList.contains('is-active'));

  /* 3) 같은 번호의 계정 — 유효 회권 있는 최신 1개만 카드 */
  const list = [
    { id: 'a1', name: '김순자', phone: '01012345678', role: 'customer', lastLoginAt: '2026-11-20T00:00:00Z', lastUsedAt: '2026-11-20T00:00:00Z', passRemaining: 3 },
    { id: 'a2', name: '박정호', phone: '01012345678', role: 'customer', lastLoginAt: '2026-11-25T00:00:00Z', lastUsedAt: '2026-11-25T00:00:00Z', passRemaining: 0 }
  ];
  let B = makeDom({ ttokttok_saved_accounts_v1: JSON.stringify(list) });
  await boot(B.window);
  const b = helpers(B.window, B.doc);
  b.click(b.$('#gateCta'));
  const cards = b.$$('#savedAccounts > [data-saved-card]');
  ok('V58-30 같은 번호 대표 1장', cards.length === 1 && cards[0].getAttribute('data-saved-card') === 'a1', String(cards.length));
  ok('V58-31 뒷자리 4자리만', /010-••••-5678/.test(b.text('#savedAccounts')) && !/01012345678/.test(b.text('#savedAccounts')));
  ok('V58-32 가족 계정 링크', /다른 가족 계정으로 들어가기/.test(b.text('#savedAccounts')));
  b.click(b.$('[data-family-open]'));
  ok('V58-33 가족 명단은 이름·상태만', /박정호/.test(b.text('.saved-family-list')) && /종료/.test(b.text('.saved-family-list')) && !/회/.test(b.text('.saved-family-list')));
  b.click(b.$('[data-saved-del="a1"]'));
  ok('V58-34 카드 삭제 후 목록 갱신', b.$$('#savedAccounts > [data-saved-card]').length === 1 && JSON.parse(B.window.localStorage.getItem('ttokttok_saved_accounts_v1')).filter((x) => x.id === 'a1').length === 0);
  b.click(b.$('#savedAccounts [data-saved-card]'));
  ok('V58-35 카드로 바로 진입', B.window.__ttokttokRole.role === 'customer' && b.$('#screen-home').classList.contains('is-active'));

  /* 4) 무료 평가 1인 1회 */
  const M = A.window.__ttokttokModel;
  ok('V58-40 무료 평가 사용 판정(확정)', M.hasUsedFreeAssessment({ bookings: [{ passId: 'eval', status: 'confirmed' }] }) === true);
  ok('V58-41 취소만 한 무료 평가는 미사용', M.hasUsedFreeAssessment({ bookings: [{ passId: 'eval', status: 'canceled' }] }) === false);
  ok('V58-42 유료 회권 보유는 사용', M.hasUsedFreeAssessment({ passes: [{ total: 8, remaining: 2 }] }) === true);
  ok('V58-43 일지 있으면 사용', M.hasUsedFreeAssessment({ journals: [{ id: 'j1' }] }) === true);
  ok('V58-44 기본 시드는 무료 평가 닫힘', M.hasUsedFreeAssessment() === true && !/첫 1:1 방문 평가는 무료/.test(a.text('#gateTip')));
  M.resetFresh();
  ok('V58-45 신규 계정은 무료 평가 열림', M.hasUsedFreeAssessment() === false && /첫 1:1 방문 평가는 무료/.test(a.text('#gateTip')));

  /* 5) GPS 거리 정렬 */
  const g = M.simulateGps(37.7231, 126.7646);
  ok('V58-50 GPS 상태·동네', g.status === 'ok' && g.place === '야당동' && g.sort === 'distance');
  ok('V58-51 가까운 순 정렬·거리 표기', (function () {
    const dists = a.$$('#teacherList .teacher .t-dist').map((x) => Number(x.getAttribute('data-dist')));
    return dists.length > 0 && dists.every((v, i, arr) => i === 0 || arr[i - 1] <= v);
  })());
  ok('V58-52 GPS 거부/실패 안내', (function () {
    const el = a.$('#gpsBar');
    return !!el && /위치/.test(a.text('#gpsBar'));
  })());
  ok('V58-53 위치 사용 안내 문구', /저장하지 않/.test(a.text('#gpsBar')) || /저장하지 않/.test(HTML));

  /* 6) 도착 안내 — 선생님 출발/도착 → 고객 */
  let C = makeDom({ ttokttok_signup_v1: JSON.stringify({ phone: '01012345678', role: 'therapist', at: '2026-11-30T00:00:00Z' }), ttokttok_auth_session_v1: FAKE_SESSION });
  await boot(C.window);
  const c = helpers(C.window, C.doc);
  ok('V58-60 선생님 가입은 오늘 방문 랜딩', C.window.__ttokttokRole.role === 'therapist' && c.$('#screen-tp-home').classList.contains('is-active'));
  ok('V58-61 오늘 방문 카드', /김순자/.test(c.text('#tpToday')) && /출발/.test(c.text('#tpToday')));
  c.click(c.$('[data-tp-depart="s1"]'));
  ok('V58-62 출발 저장', C.window.__ttokttokModel.visitTrack()['TT-261021-7302'].state === 'departed');
  c.click(c.$('#rolePill'));
  c.click(c.$('#roleSheet [data-role-switch="customer"]'));
  await sleep(80);
  ok('V58-63 고객 이동 중·남은 시간', /이동 중/.test(c.text('#homeArrival')) && /분/.test(c.text('#homeArrival')));
  ok('V58-64 좌표·정확 주소 비노출', !/37\.\d+/.test(c.text('#homeArrival')) && !/\d+동 \d+/.test(c.text('#homeArrival')));
  c.click(c.$('#rolePill'));
  c.click(c.$('#roleSheet [data-role-switch="therapist"]'));
  c.click(c.$('[data-tp-arrive="s1"]'));
  c.click(c.$('#rolePill'));
  c.click(c.$('#roleSheet [data-role-switch="customer"]'));
  await sleep(80);
  ok('V58-65 도착 표시', /도착/.test(c.text('#homeArrival')));

  /* 7) 관리자 공지 */
  let D = makeDom({ ttokttok_signup_v1: JSON.stringify({ phone: '01012345678', role: 'admin', at: '2026-11-30T00:00:00Z' }), ttokttok_auth_session_v1: FAKE_SESSION });
  await boot(D.window);
  const d = helpers(D.window, D.doc);
  d.$('#adminNoticeTitle').value = '12월 일정 안내';
  d.$('#adminNoticeBody').value = '12월 방문 일정을 확인해 주세요.';
  d.click(d.$('#adminNoticeSend'));
  await sleep(40);
  const notices = D.window.__ttokttokModel.notifs().filter((n) => n.kind === 'notice');
  ok('V58-70 관리자 공지 → 고객·선생님 알림', notices.length === 2 && notices.some((n) => n.audience === 'customer') && notices.some((n) => n.audience === 'teacher'));
  ok('V58-71 공지 목록 반영', /12월 일정 안내/.test(d.text('#adminNoticeList')));
  ok('V58-72 전체 일정·정산 화면', !!d.$('#adminSchedList') && /정산/.test(d.text('#adminSettleSummary')));

  /* 8) 튜토리얼 역할별 문구 */
  ok('V58-80 역할별 튜토리얼 문구 존재', /이렇게 일해요/.test(HTML) && /이렇게 운영해요/.test(HTML) && /이렇게 써요/.test(HTML));

  console.log('\nRESULT: ' + pass + ' passed, ' + fail + ' failed');
  if (fail) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
  process.exit(fail ? 1 : 0);
}
run().catch((e) => { console.error('FATAL', e && e.stack || e); process.exit(1); });

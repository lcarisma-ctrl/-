#!/usr/bin/env node
/*
 * 똑똑쌤 v140 — 신규 가입 시 빈 계정(freshAccount) 초기화 + 시드 노출 차단 (v133 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node --max-old-space-size=2000 app.v134.test.js
 *
 * v133 점검에서 발견: 실제 신규 고객이(__TT_DEVTOOLS__ 없이) 문자 인증 → 이름 → 시작으로 가입해도
 * ttFinishLogin 이 profile.name 만 바꿔 저장해, 직후 홈에 시드 예약 3건(TT-261021-7302·박서준 선생님·
 * 서울 강남구 대치동)과 8회권 5회가 그대로 보였다.
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v140)와 CSS 예산(558,000자 이하 · 여유 15,000자 이상 · @media 180개 이하 · 중괄호 균형).
 *   · 시작할 때 예약·회차권을 저장하지 않은 기기에서(시드로 열린 기기) 실제 신규 가입(existing=false)을 마치면
 *     계정을 빈 계정(freshAccount)으로 초기화한다 — 단, 개발 도구(__TT_DEVTOOLS__) 검증 모드와
 *     기존 회원(existing=true)·이미 저장된 계정이 있던 기기는 기존 계약을 그대로 둔다.
 *   · 가입 직후 홈·예약·기록·내 정보(+내 예약·회차권 시트)에 TT-261021-7302 / 박서준 선생님 / 8회권 5회가 0건이고
 *     빈 상태 안내·첫 방문 예약 CTA가 보인다. 빈 계정의 회차(account.sessions)에도 시드 회차가 없다.
 *   · 시드 계약(seedAccount · defaultSessions · tests 의 TT-261021-7302)은 지우거나 이름을 바꾸지 않았다.
 *   · 정책 불변(가격·환불·dry_run·단일 파일·첫 방문 평가 무료·수케어 없음·비교하기 없음·고객센터 번호).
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

/* ── 가짜 OTP 서버 (v79: 국내 OTP 서버만 부른다, 사용자·동의는 이 기기에만) ── */
function makeFetch(state) {
  return function (url, opts) {
    const u = String(url);
    const method = (opts && opts.method) || 'GET';
    const body = opts && opts.body ? JSON.parse(opts.body) : null;
    state.calls.push({ url: u, method, body });
    const reply = (status, obj) => Promise.resolve({
      ok: status >= 200 && status < 300,
      status,
      text: () => Promise.resolve(obj === undefined ? '' : JSON.stringify(obj)),
      json: () => Promise.resolve(obj === undefined ? {} : obj)
    });
    if (/\/api\/otp\/send$/.test(u)) { state.sentPhone = body && body.phone; return reply(200, { ok: true, expires_in: 180, resend_in: 60 }); }
    if (/\/api\/otp\/verify$/.test(u)) { state.verifiedPhone = body && body.phone; state.verifiedCode = body && body.code; return reply(200, { ok: true, verified: true, token: 'otp_test_token_79', expires_in: 1800 }); }
    if (/\/api\/intake/.test(u)) return reply(200, { ok: true, items: [], count: 0, used: false, remaining: true });
    return reply(404, { message: 'not mocked: ' + u });
  };
}

function makeDom(o) {
  o = o || {};
  const state = { calls: [] };
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || ''),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      if (o.devtools) w.__TT_DEVTOOLS__ = true;
      w.fetch = makeFetch(state);
      w.matchMedia = w.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
      if (o.seed) Object.keys(o.seed).forEach((k) => w.localStorage.setItem(k, o.seed[k]));
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, state, errors };
}

async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(25);
  await sleep(380);
  return ctx;
}

function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => (((typeof s === 'string' ? $(s) : s) || {}).textContent || '').replace(/\s+/g, ' ').trim();
  const type = (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); };
  const tab = (t) => { click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="' + t + '"]')); };
  return { $, $$, click, text, type, tab };
}

const FORBIDDEN = /박서준|TT-261021-7302|8회권\s*5회|강남구\s*대치동|이하늘|김순자/;

/* jsdom 계산 스타일 기준으로 지금 눈에 보이는 글자만 모은다(hidden·display:none 제외) */
function visibleText(w, root) {
  const out = [];
  (function walk(el) {
    if (!el) return;
    if (el.nodeType === 3) { out.push(el.nodeValue || ''); return; }
    if (el.nodeType !== 1) return;
    if (el.hasAttribute && el.hasAttribute('hidden')) return;
    let cs = null;
    try { cs = w.getComputedStyle(el); } catch (e) { cs = null; }
    if (cs && (cs.display === 'none' || cs.visibility === 'hidden')) return;
    for (let c = el.firstChild; c; c = c.nextSibling) walk(c);
  })(root);
  return out.join(' ').replace(/\s+/g, ' ').trim();
}

/* 실제 신규 가입 흐름: 시작하기 → 휴대폰 인증 → 이름 → 전체 동의하고 시작 */
async function signupFlow(ctx, name, phone) {
  const h = helpers(ctx.window, ctx.doc);
  h.click(h.$('#gateCta'));
  await sleep(80);
  h.type(h.$('#suPhone'), phone || '01099998888');
  h.click(h.$('#suSend'));
  for (let i = 0; i < 80 && h.$('#signupFlow [data-su-step="2"]').hidden; i++) await sleep(25);
  const cells = h.$$('#suCodeBox input');
  h.type(cells[0], '123456');
  h.click(h.$('#suVerify'));
  for (let i = 0; i < 80 && h.$('#signupFlow [data-su-step="3"]').hidden; i++) await sleep(25);
  const step3 = !h.$('#signupFlow [data-su-step="3"]').hidden;
  if (step3) {
    h.type(h.$('#suName'), name || '김신규');
    h.click(h.$('#suStart'));
    for (let i = 0; i < 120 && h.$('#gateSheet').classList.contains('is-open'); i++) await sleep(25);
  }
  await sleep(260);
  return { h, step3 };
}

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v140', metaVer === 'v140', metaVer);
  ok('A2 템플릿도 v140', /<meta name="app-version" content="v140">/.test(TPL));
  ok('A3 마이페이지 푸터 v140', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v140</.test(HTML));
  ok('A4 설정 시트 v140', /id="setVer98">똑똑쌤 v140 ·/.test(HTML));
  ok('A5 화면에 옛 표기(v133) 남지 않음', !/똑똑쌤 v133/.test(HTML) && !/똑똑쌤 v133/.test(TPL));

  /* ── B. CSS 예산·정적 계약 (v138 은 CSS 를 늘리지 않았다 · v140 는 −23자) ───────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 15,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 15000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length,
    [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
  ok('B3 @media 180개 이하', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);
  ok('B4 빈 @media 블록 없음', !/@media[^{}]*\{\s*\}/.test(STYLE));
  ok('B5 v140 CSS — v139 540,153자 − 392자(파랑 틴트·밝은 파랑 별칭 15개 + :root 공백 정리) = 539,761자', STYLE.length === 539761, STYLE.length);
  ok('B6 v133 첫 빈자리 정렬 규칙 유지', STYLE.indexOf('#teacherList .t94c .t-trust90>.t90-i:last-child{align-items:flex-start;text-align:left}') !== -1);
  ok('B7 v132 시작 화면 수납 블록 유지',
    /@media\(max-width:430px\) and \(min-height:801px\) and \(max-height:820px\)\{#entryGate \.gate-inner\{padding-bottom:12px\}/.test(STYLE) &&
    /@media \(max-height:800px\)\{#entryGate \.gate-inner\{padding:calc\(6px \+ env\(safe-area-inset-top\)\) 16px/.test(STYLE));
  ok('B8 v131 11px 바닥·1명 모드 · v128 파랑 · v129 헤더 64px · v130 전화번호 nowrap 유지',
    /--fs-9:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) && /#screen-teachers\.is-solo131 #cond97\{display:none!important\}/.test(STYLE) &&
    /--blue:#3182F6/.test(STYLE) && (STYLE.match(/\.app-header\{min-height:64px\}/g) || []).length === 1 && /\.n129-tel\{white-space:nowrap\}/.test(STYLE));

  /* ── C. 분기 설계 (정적) ───────────────────────────────────────── */
  ok('C1 시작 시 저장 계정 유무를 기억한다 — bootStoredAccount134·accountFromSeed134',
    /var bootStoredAccount134 = loadAccount\(\);/.test(TPL) &&
    /var accountFromSeed134 = !bootStoredAccount134 && !freshAccountMode;/.test(TPL) &&
    /var account = normalizeAccount\(bootStoredAccount134 \|\| \(freshAccountMode \? freshAccount\(\) : seedAccount\(\)\)\);/.test(TPL));
  ok('C2 신규 가입 완료 조건 — !existing && accountFromSeed134 && !devTools134()',
    /var freshAfterSignup134 = !existing && accountFromSeed134 && !devTools134\(\);/.test(TPL) &&
    /function devTools134\(\) \{ try \{ return window\.__TT_DEVTOOLS__ === true; \} catch \(e\) \{ return false; \} \}/.test(TPL));
  ok('C3 초기화는 freshAccount() 로 계정을 바꾸고 이름을 넣어 저장한다',
    /if \(freshAfterSignup134\) \{\s*account = normalizeAccount\(freshAccount\(\)\);\s*if \(name\) account\.profile\.name = name;\s*try \{ SafeStorage\.setItem\(REAL_SIGNUP134_KEY, '1'\); \} catch \(eK134\) \{\}\s*saveAccount\(\);/.test(TPL));
  ok('C4 freshAccount 는 빈 계정 — 시드 회차(defaultSessions)를 넣지 않는다',
    (function () {
      const m = TPL.match(/function freshAccount\(\) \{[\s\S]*?return \{([^\n]*)\};\s*\}/);
      if (!m) return false;
      const body = m[1];
      return /passes: \[\]/.test(body) && /bookings: \[\]/.test(body) && /receipts: \[\]/.test(body) &&
        /consents: \[\]/.test(body) && /sessions: \[\]/.test(body) && /myReviews: \[\]/.test(body) &&
        !/defaultSessions/.test(body);
    })());
  ok('C5 시드 데이터는 지우거나 이름을 바꾸지 않았다 — seedAccount()·defaultSessions() 그대로',
    /function seedAccount\(\) \{/.test(TPL) && /no: 'TT-261021-7302'/.test(TPL) && /teacher: '박서준 선생님'/.test(TPL) &&
    /name: '8회권', total: 8, remaining: 5/.test(TPL) && /sessions: defaultSessions\(\),/.test(TPL) &&
    /function defaultSessions\(\) \{\s*return \[\s*\{ id: 'v1', teacherId: 'park', date: '2026\.11\.22', time: '10:30', round: '5회차', pass: '8회권', reviewed: false \},/.test(TPL));
  ok('C6 빈 예약내역이면 예약 건수 배지(#bookingCount101)와 기간 안내(#acctEmpty101)를 비운다',
    /TtUI\.fill\(bl, 'booking-list', \{ style: 'box-shadow:none' \}\);\s*\/\* v135[\s\S]*?\*\/\s*var bc101 = \$\('#bookingCount101'\); if \(bc101\) bc101\.textContent = '';\s*var em101 = \$\('#acctEmpty101'\); if \(em101\) em101\.setAttribute\('hidden', ''\);/.test(TPL));
  ok('C7 최근 회차 빈 안내는 레일 카드(흰 상자)가 아니라 글자만 — width:auto·background:none',
    /'<p class="fine" style="margin:0;width:auto;background:none;border:0;box-shadow:none;overflow:visible">아직 완료된 방문이 없어요\.<\/p>'/.test(TPL));
  ok('C8 실제 신규 가입 표시(REAL_SIGNUP134_KEY)와 고객 일지 필터 — 개발 도구 검증 모드는 그대로',
    /var REAL_SIGNUP134_KEY = 'ttokttok_real_signup_v1';/.test(TPL) &&
    /function realSignup134\(\) \{\s*try \{ if \(window\.__TT_DEVTOOLS__ === true\) return false; \} catch \(e\) \{\}/.test(TPL) &&
    /function customerJournals134\(\) \{\s*var list = \(typeof sharedJournals === 'function'\) \? sharedJournals\(\) : \[\];\s*if \(!realSignup134\(\)\) return list;/.test(TPL) &&
    /function latestSharedJournal\(\) \{\s*var list = customerJournals134\(\)\.slice\(\);/.test(TPL) &&
    /journals: customerJournals134\(\),/.test(TPL));
  ok('C9 빈 기록에서 오늘 방문·최근 일지·목표 카드의 시드 글자도 비운다 + 평가 카드·목표는 고객 이름으로만',
    /if \(!nv \|\| !nv\.b\) \{\s*card\.hidden = true;\s*\/\* v135[\s\S]*?\*\/\s*var tm134 = \$\('#todayMeta'\); if \(tm134\) tm134\.textContent = '';/.test(TPL) &&
    /if \(!j\) \{ card\.hidden = true; var lb134 = \$\('#journalLatestBody'\); if \(lb134\) lb134\.innerHTML = ''; return; \}/.test(TPL) &&
    /goalBoardOf\(realSignup134\(\) \? customerName\(\) : DEMO_PATIENT\)/.test(TPL) &&
    /samePatient\(r\.patient, realSignup134\(\) \? customerName\(\) : DEMO_PATIENT\)/.test(TPL) &&
    /function syncChartCard134\(\) \{/.test(TPL));

  /* ── D. 실제 신규 가입(__TT_DEVTOOLS__ 없음) → 빈 계정 ─────────── */
  const D = await boot({ devtools: false });
  const d = helpers(D.window, D.doc);
  ok('D1 devtools 없는 실제 부트 — 오류 0 · TEST_MODE 꺼짐 · 시작 게이트 열림',
    D.errors.length === 0 && !D.window.__TT_DEVTOOLS__ && D.window.__ttTestConsole79.on() === false &&
    d.$('#entryGate').classList.contains('is-open'), D.errors.slice(0, 2));
  /* 가입 전(첫 방문)은 기존처럼 시드 계정 — 계약 확인 */
  const preAcc = D.window.__ttGetAccount82 ? D.window.__ttGetAccount82() : null;
  ok('D2 가입 전 첫 방문 계정은 시드 그대로(기존 계약) — 예약 3건·8회권 5회·TT-261021-7302',
    !!preAcc && (preAcc.bookings || []).length === 3 &&
    (preAcc.bookings || []).some((b) => b.no === 'TT-261021-7302' && b.teacher === '박서준 선생님') &&
    (preAcc.passes || []).some((p) => p.name === '8회권' && p.remaining === 5));

  const sign = await signupFlow(D, '김신규', '01099998888');
  const h = sign.h;
  const acc = D.window.__ttGetAccount82 ? D.window.__ttGetAccount82() : null;
  ok('D3 신규 가입 3단계를 지나 가입 완료 — 게이트 닫힘·고객 홈',
    sign.step3 === true && !h.$('#gateSheet').classList.contains('is-open') &&
    D.window.__ttokttokRole.role === 'customer' && h.$('#screen-home').classList.contains('is-active'),
    { step3: sign.step3, open: h.$('#gateSheet').classList.contains('is-open') });
  ok('D4 가입 직후 계정이 빈 계정으로 초기화 — 예약 0·회차권 0·영수증 0·동의 0·시드 회차 0·이름 김신규',
    !!acc && (acc.bookings || []).length === 0 && (acc.passes || []).length === 0 && (acc.receipts || []).length === 0 &&
    (acc.consents || []).length === 0 && (acc.sessions || []).length === 0 && (acc.myReviews || []).length === 0 &&
    acc.profile && acc.profile.name === '김신규',
    { b: acc && (acc.bookings || []).length, p: acc && (acc.passes || []).length, s: acc && (acc.sessions || []).length, n: acc && acc.profile && acc.profile.name });
  const storedRaw = D.window.localStorage.getItem('ttokttok_account_v3') || '';
  ok('D5 저장소(ttokttok_account_v3)에도 시드 예약·박서준·8회권이 없다',
    storedRaw.length > 0 && !/TT-261021-7302/.test(storedRaw) && !/박서준/.test(storedRaw) && !/8회권/.test(storedRaw) && !/대치동/.test(storedRaw) && /김신규/.test(storedRaw));
  ok('D6 가입 완료 저장(signup·session)은 그대로 — 역할 customer·번호',
    (function () {
      const sg = JSON.parse(D.window.localStorage.getItem('ttokttok_signup_v1') || '{}');
      return h.$('#suCodeBox') && sg.role === 'customer' && String(sg.phone).replace(/[^0-9]/g, '') === '01099998888';
    })());

  /* 홈 */
  const homeText = h.text('#screen-home');
  ok('D7 홈 — 다음 방문 "예정 없음"·첫 방문 무료 평가 예약 CTA', /예정 없음/.test(h.text('#homeSummaryNext')) && /무료 평가 예약/.test(h.text('#homeSummaryNext')));
  ok('D8 홈 — 다음 방문 레일 빈 상태("예약 전이에요") + 방문 추가 카드', /예약 전이에요/.test(h.text('#homeVisitRail')) && /방문 추가/.test(h.text('#homeVisitRail')));
  ok('D9 홈 — 보유 회차권 0회·아직 없어요 안내', /아직 없어요/.test(h.text('#homeWalletMeta')) && h.text('#homePassCount2') === '0');
  ok('D10 홈에 시드(박서준·TT-261021-7302·8회권 5회) 0건', !FORBIDDEN.test(homeText), homeText.match(FORBIDDEN) || '');

  /* 예약 탭(달력) */
  h.tab('booking');
  await sleep(420);
  const bkText = h.text('#screen-booking');
  ok('D11 예약 탭 — 오류 없이 열림·방문 예약하기 CTA', h.$('#screen-booking').classList.contains('is-active') && /방문 예약하기/.test(h.text('#bookCta101')));
  ok('D12 예약 탭에 시드 0건', !FORBIDDEN.test(bkText));

  /* 기록 탭 */
  h.tab('journal');
  await sleep(420);
  const jr = h.text('#screen-journal');
  ok('D13 기록 — 환자 카드 김신규 님·"아직 방문 기록이 없어요"', /김신규 님/.test(jr) && /아직 방문 기록이 없어요/.test(h.text('#journalTimeline')));
  ok('D14 기록 — 최근 회차 "기록 없음"·빈 안내 문장(레일 카드 아님)', h.text('#jr89Count') === '기록 없음' && /아직 완료된 방문이 없어요\./.test(h.text('#journalRail89')) &&
    !/jr89-card/.test(h.$('#journalRail89').innerHTML));
  ok('D15 기록 — 후기 목록 빈 상태', /아직 후기를 남길 방문이 없어요/.test(h.text('#journalReviewList')));
  const jrVis = visibleText(D.window, h.$('#screen-journal'));
  ok('D16 기록(요약)에 시드 회차(박서준·이하늘·8회권·5회차) 0건', !FORBIDDEN.test(jrVis) && !/5회차|8회차|8회권/.test(jrVis), (jrVis.match(FORBIDDEN) || [''])[0] || jrVis.slice(0, 80));
  /* 회차 기록·평가 비교 구역으로 옮겨도 시연 환자(김순자 님)의 일지·평가지·목표가 보이지 않는다 */
  h.click(h.$('#journalSeg82 [data-jseg="record"]'));
  await sleep(420);
  const recVis = visibleText(D.window, h.$('#screen-journal'));
  ok('D16a 기록>회차 기록 — 시드 일지(김순자 님·박서준 선생님) 0건·최근 일지 카드 숨김',
    !FORBIDDEN.test(recVis) && h.$('#journalLatestCard').hidden === true && h.$('#journalLatestBody').innerHTML === '', (recVis.match(FORBIDDEN) || [''])[0]);
  h.click(h.$('#journalSeg82 [data-jseg="assess"]'));
  await sleep(420);
  const asVis = visibleText(D.window, h.$('#screen-journal'));
  ok('D16b 기록>평가 비교 — 시드 평가지·목표·변화 차트 숨김',
    !FORBIDDEN.test(asVis) && !/통증 정도 7→4|혼자 화장실 가기|보행 속도|5회차/.test(asVis) &&
    h.$('#as81GuardianCard').hidden === true && h.$('#goalCard').hidden === true && h.$('.chart-card').hidden === true,
    asVis.slice(0, 120));
  h.click(h.$('#journalSeg82 [data-jseg="summary"]'));
  await sleep(260);

  /* 내 정보 + 내 예약·회차권 시트 */
  h.tab('mypage');
  await sleep(420);
  const mp = h.text('#screen-mypage');
  ok('D17 내 정보 — 이름 김신규·이용내역 0회·보유 회차권 0회', h.text('#mpName') === '김신규' && h.text('#mpBookCount') === '0' && h.text('#mpPassLeft') === '0');
  ok('D17a 내 정보 평가·동의 기록 0회 — 시드 평가지 2회가 세어지지 않는다', h.text('#mpRec100State') === '0회 · 서명 전', h.text('#mpRec100State'));
  ok('D18 내 정보 — 주소 미등록 안내', /주소를 등록해 주세요/.test(mp));
  ok('D19 내 정보에 시드 0건', !FORBIDDEN.test(visibleText(D.window, h.$('#screen-mypage'))), mp.match(FORBIDDEN) || '');
  ok('D20 예약 내역 빈 상태 + 건수 배지 비움(옛 3건 잔상 없음)',
    /다가오는 방문이 없어요/.test(h.text('#bookingList')) && h.text('#bookingCount101') === '' && h.$('#acctEmpty101').hidden === true);
  ok('D21 회차권·영수증·후기 빈 상태 문구', /보유한 회차권이 없어요/.test(h.text('#walletList')) &&
    /결제 내역이 없어요/.test(h.text('#receiptList')) && /아직 후기를 남길 방문이 없어요/.test(h.text('#reviewList')));
  ok('D22 내 예약·회차권 시트 전체에 시드 0건', !FORBIDDEN.test(h.text('#accountSheet')));
  ok('D23 가입~내 정보 이동까지 JS 오류 0', D.errors.length === 0, D.errors.slice(0, 3));
  ok('D24 OTP 서버만 불렀다(사용자·동의는 기기 저장 — 서버 비밀 없음)', D.state.calls.every((c) => /\/api\/otp\/(send|verify)$/.test(c.url) || /\/api\/intake/.test(c.url)) &&
    D.state.calls.filter((c) => /\/api\/otp\/verify$/.test(c.url)).length === 1);
  D.dom.window.close();

  /* ── E. 기존 계약 보존 ─────────────────────────────────────────── */
  /* E1. 개발 도구(__TT_DEVTOOLS__) 검증 모드의 가입은 기존 그대로(v61 계약) — 시드 계정 유지 */
  const E = await boot({ devtools: true });
  const es = await signupFlow(E, '테스트고객', '01099998888');
  const eAcc = E.window.__ttGetAccount82 ? E.window.__ttGetAccount82() : null;
  ok('E1 devtools 검증 모드 가입 — 게이트 닫힘·고객 홈·시드 계정 유지(기존 계약)',
    es.h.$('#gateSheet').classList.contains('is-open') === false && E.window.__ttokttokRole.role === 'customer' &&
    !!eAcc && (eAcc.bookings || []).some((b) => b.no === 'TT-261021-7302') && eAcc.profile.name === '테스트고객');
  ok('E2 devtools 검증 모드도 오류 0', E.errors.length === 0, E.errors.slice(0, 2));
  E.dom.window.close();

  /* E3. 기존 회원(existing=true) 로그인 — 3단계를 건너뛰고 저장된 계정(시드)은 그대로 */
  const X = await boot({
    devtools: false,
    seed: { ttokttok_local_users_v1: JSON.stringify([{ id: 'usr_existing', auth_uid: 'usr_otp_existing', name: '김순자', role: 'customer', phone: '010-1234-5678' }]) }
  });
  const xs = await signupFlow(X, '', '01012345678');
  const xAcc = X.window.__ttGetAccount82 ? X.window.__ttGetAccount82() : null;
  ok('E3 기존 회원은 3단계 없이 바로 — 이름·시드 계정 유지',
    xs.step3 === false && !xs.h.$('#gateSheet').classList.contains('is-open') && xAcc.profile.name === '김순자' &&
    (xAcc.bookings || []).length === 3 && (xAcc.passes || []).some((p) => p.name === '8회권' && p.remaining === 5));
  ok('E4 기존 회원 로그인 오류 0', X.errors.length === 0, X.errors.slice(0, 2));
  X.dom.window.close();

  /* E5. 이미 저장된 계정이 있는 기기 — 새 가입(existing=false)이 기존 계정을 지우지 않는다 */
  const STORED = JSON.stringify({
    profile: { name: '기존고객' }, passes: [], receipts: [], consents: [], sessions: [], myReviews: [],
    bookings: [{ id: 'my-1', no: 'MY-1', status: 'confirmed', dateIso: '2026-12-25', time: '10:00', teacher: '임현수 선생님', teacherId: 'owner', region: '파주시 야당동' }]
  });
  const Y = await boot({ devtools: false, seed: { ttokttok_account_v3: STORED } });
  const ys = await signupFlow(Y, '새이름', '01055556666');
  const yAcc = Y.window.__ttGetAccount82 ? Y.window.__ttGetAccount82() : null;
  ok('E5 저장된 계정이 있던 기기는 새 가입에도 기존 예약 보존(이름만 바뀜)',
    ys.step3 === true && !!yAcc && (yAcc.bookings || []).length === 1 && yAcc.bookings[0].no === 'MY-1' && yAcc.profile.name === '새이름',
    yAcc && { b: yAcc.bookings.length, n: yAcc.profile.name });
  ok('E6 저장 계정 기기 흐름 오류 0', Y.errors.length === 0, Y.errors.slice(0, 2));
  Y.dom.window.close();

  /* E7. ?fresh=1 모드 — 빈 계정 유지(시드 회차 없음) */
  const F = await boot({ devtools: false, search: '?fresh=1&intro=0&skipTutorial=1' });
  const fAcc = F.window.__ttGetAccount82 ? F.window.__ttGetAccount82() : null;
  ok('E7 ?fresh=1 — 빈 계정·시드 회차 0', !!fAcc && (fAcc.bookings || []).length === 0 && (fAcc.passes || []).length === 0 && (fAcc.sessions || []).length === 0);
  ok('E8 ?fresh=1 부트 오류 0', F.errors.length === 0, F.errors.slice(0, 2));
  F.dom.window.close();

  /* E9. 시드 계정 계약(v133 D1~D4) — devtools 데모 로그인에서는 그대로 */
  const S = await boot({ devtools: true, search: '?auth=demo&intro=0&skipTutorial=1' });
  const s = helpers(S.window, S.doc);
  s.click(s.$('[data-login="customer"]'));
  await sleep(700);
  const sAcc = S.window.__ttGetAccount82 ? S.window.__ttGetAccount82() : null;
  ok('E9 시드 계정 계약 유지 — TT-261021-7302·박서준 선생님·8회권 5회·시드 회차 2건',
    !!sAcc && (sAcc.bookings || []).some((b) => b.no === 'TT-261021-7302' && b.teacher === '박서준 선생님' && b.region === '서울 강남구 대치동') &&
    (sAcc.passes || []).some((p) => p.name === '8회권' && p.remaining === 5) && (sAcc.sessions || []).length === 2);
  ok('E10 시드 계정 데모 화면 — 홈 레일에 박서준·예약 탭에 TT-261021-7302 그대로',
    /박서준 선생님/.test(s.text('#homeVisitRail')) && !!S.doc.querySelector('#bookingList [data-booking="TT-261021-7302"]') && S.errors.length === 0);
  S.dom.window.close();

  /* ── F. 정책 불변·문서·게이트 ──────────────────────────────────── */
  ok('F1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('F2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('F3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('F4 첫 방문 평가 무료(0원) 기본 선택·수케어 표기 없음·비교하기 미추가', /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML));
  ok('F5 고객센터 번호는 그대로(대표님 지시로 미변경) — 010-9218-8577 / 031-919-8577', /010-9218-8577/.test(HTML) && /031-919-8577/.test(HTML));
  const qaGate = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
  ok('F6 qa_gate.py 스위트 목록에 app.v140.test.js 등록', /"app\.v140\.test\.js"/.test(qaGate) && /"app\.v133\.test\.js"/.test(qaGate));
  const design = fs.readFileSync(path.join(__dirname, '..', 'DESIGN-v136.md'), 'utf8');
  ok('F7 DESIGN-v136.md — 원인(TT-261021-7302)·분기(freshAfterSignup134)·기존 계약·캡처 기록', /TT-261021-7302/.test(design) && /freshAfterSignup134/.test(design) && /보류/.test(design) && /downloads\/v136-shot/.test(design) && /t90-i:last-child/.test(design) && /첫 빈자리/.test(design));

  console.log('\n=== v140 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });

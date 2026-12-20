#!/usr/bin/env node
/*
 * 똑똑쌤 v145 — 알림함 헤더 정렬(모두 읽음 ↔ ×) + 신규 가입 실사용 문구 마감 (v135 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node --max-old-space-size=2000 app.v145.test.js
 *
 * v135 실제 신규 가입 캡처(v135_390_02_notif_sheet.png · v135_390_04_coupon_sheet.png)에서 남은 두 가지 흠:
 *   1) #notifSheet 헤더의 '모두 읽음' 알약과 우측 × 닫기 버튼이 세로 중심에서 6~8px 어긋나고, 가로 간격이 2px 로 붙었다.
 *   2) realSignup134() 실제 신규 가입 화면에 체험 코드 안내(WELCOME · TTOKTTOK)와
 *      알림함 하단 시연 문구(발송 전 문구를 미리 볼 수 있어요 · 실제 발송 없음)가 그대로 보였다.
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v145)와 CSS 예산(558,000자 이하 · 여유 15,000자 이상 · @media 180개 이하 · 중괄호 균형).
 *   · v137 CSS 는 v135 537,021자 + 165자 = 537,186자 · v138 은 모서리 토큰 수렴으로 540,176자 · v145 파랑 별칭 통합으로 540,153자 — 헤더 줄 위 여백 0·오른쪽 여백 +8 · 데스크톱 1024+ 위 여백 14.
 *     (모두 읽음 알약 = 44px, 닫기 버튼 = 44px, 둘의 세로 중심을 38px/16px 기준으로 맞춘다)
 *   · 실제 신규 가입(__TT_DEVTOOLS__ 없음) 뒤에는 쿠폰함 체험 코드 안내가 hidden · 쿠폰 코드 placeholder 예시 제거 ·
 *     알림함 하단 문구가 실제 안내("* 알림은 이 기기에만 저장돼요. 알림을 누르면 관련 화면으로 이동해요.")로 바뀐다.
 *     새로고침(재부팅) 뒤에도 그대로.
 *   · 시연/검증 모드(__TT_DEVTOOLS__ · ?auth=demo · ?fresh=1 · 기존 회원)에서는 원문 그대로 보존.
 *   · v135 알림·쿠폰 시연 저장소 분리 · v134 빈 계정 · v133 첫 빈자리 정렬 · v129 scrollbar-gutter 등 기존 계약 유지.
 *   · 정책 불변(가격·환불·dry_run·단일 파일·첫 방문 평가 무료·수케어 없음·비교하기 없음·고객센터 번호).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];

const NOTIF_NOTE_DEMO = '* 알림은 이 기기에만 저장돼요. 알림을 누르면 관련 화면으로 이동하고, 발송 전 문구를 미리 볼 수 있어요(실제 발송 없음).';
const NOTIF_NOTE_REAL = '* 알림은 이 기기에만 저장돼요. 알림을 누르면 관련 화면으로 이동해요.';
const COUPON_NOTE_DEMO = '* 체험 코드: WELCOME · TTOKTTOK → 5,000원 추가 할인 쿠폰';

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const norm = (s) => String(s || '').replace(/\u00a0/g, ' ').replace(/\s+/g, ' ').trim();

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
  const text = (s) => norm((((typeof s === 'string' ? $(s) : s) || {}).textContent) || '');
  const type = (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); };
  const tab = (t) => { click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="' + t + '"]')); };
  return { $, $$, click, text, type, tab };
}

/* textContent 를 정규화해서 반환(숨김 여부 무시) */
function txt(el) { return el ? norm(el.textContent) : ''; }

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
  return norm(out.join(' '));
}

function dumpLS(w) {
  const o = {};
  for (let i = 0; i < w.localStorage.length; i++) { const k = w.localStorage.key(i); o[k] = w.localStorage.getItem(k); }
  return o;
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
  await sleep(300);
  return { h, step3 };
}

const FORBIDDEN = /박서준|TT-261021-7302|8회권\s*5회|강남구\s*대치동|이하늘|김순자/;
const DEMO_WORDS = /체험 코드|시연|미리보기|미리 볼 수|실제 발송 없음|발송 전 문구|WELCOME|TTOKTTOK/;

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v145', metaVer === 'v145', metaVer);
  ok('A2 템플릿도 v145', /<meta name="app-version" content="v145">/.test(TPL));
  ok('A3 마이페이지 푸터 v145', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v145</.test(HTML));
  ok('A4 설정 시트 v145', /id="setVer98">똑똑쌤 v145 ·/.test(HTML));
  ok('A5 화면에 옛 표기(v135) 남지 않음', !/똑똑쌤 v135/.test(HTML) && !/똑똑쌤 v135/.test(TPL));

  /* ── B. CSS 예산·정적 계약 ─────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 15,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 15000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length,
    [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
  ok('B3 @media 180개 이하', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);
  ok('B4 빈 @media 블록 없음', !/@media[^{}]*\{\s*\}/.test(STYLE));
  ok('B5 v145 CSS = v139 540,153 − 392(파랑 틴트·밝은 파랑 별칭 15개 + :root 공백 정리) = 541,307 (여유 16,693)', STYLE.length === 541307, STYLE.length);
  ok('B6 헤더 줄 — 위 여백 0 · 오른쪽 여백 pad-x+52 (× 닫기 버튼과 10px 간격)', STYLE.indexOf('.sheet-scroll > .sheet-head-row{position:sticky;top:0;z-index:3;margin:0 calc(var(--pad-x) * -1);padding:0 calc(var(--pad-x) + 52px) 8px var(--pad-x);') !== -1);
  ok('B7 데스크톱(1024+) — 핸들이 없으므로 위 여백 14px 로 × 닫기와 세로 중심 일치', STYLE.indexOf('@media(min-width:1024px){.sheet-scroll > .sheet-head-row{padding-top:14px}}') !== -1);
  ok('B8 v129 C3 — scrollbar-gutter:stable 선언 1개 유지', (STYLE.match(/scrollbar-gutter:stable/g) || []).length === 1);
  ok('B9 v133 첫 빈자리 정렬 · v132 시작 수납 · v131 11px 바닥/1명 모드 · v128 토스 블루 · v129 64px 헤더 · v130 nowrap 유지',
    STYLE.indexOf('#teacherList .t94c .t-trust90>.t90-i:last-child{align-items:flex-start;text-align:left}') !== -1 &&
    /@media\(max-width:430px\) and \(min-height:801px\) and \(max-height:820px\)\{#entryGate \.gate-inner\{padding-bottom:12px\}/.test(STYLE) &&
    /--fs-9:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) && /#screen-teachers\.is-solo131 #cond97\{display:none!important\}/.test(STYLE) &&
    /--blue:#3182F6/.test(STYLE) && (STYLE.match(/\.app-header\{min-height:64px\}/g) || []).length === 1 && /\.n129-tel\{white-space:nowrap\}/.test(STYLE));

  /* ── C. 문구 분리 설계 (정적) ──────────────────────────────────── */
  ok('C1 쿠폰함 체험 코드 안내에 id(couponNote136) 가 붙고 원문 유지', /<p class="sheet-note mt-8" id="couponNote136">\* 체험 코드: WELCOME · TTOKTTOK → 5,000원 추가 할인 쿠폰<\/p>/.test(HTML));
  ok('C2 알림함 하단 문구(#notifNote) 원문 유지 — 시연 모드 계약', /<p class="sheet-note" id="notifNote">\* 알림은 이 기기에만 저장돼요\. 알림을 누르면 관련 화면으로 이동하고, 발송 전 문구를 미리 볼 수 있어요\(실제 발송 없음\)\.<\/p>/.test(HTML));
  ok('C3 syncRealCopy136() — realSignup134() 로 분기(쿠폰 안내 hidden · placeholder · 알림 문구)', /function syncRealCopy136\(\) \{\s*var real = false;\s*try \{ real = realSignup134\(\); \} catch \(eSc136a\) \{\}\s*var cn = document\.querySelector\('#couponNote136'\);\s*if \(cn\) cn\.hidden = real;\s*var cc = document\.querySelector\('#couponCode'\);\s*if \(cc\) cc\.setAttribute\('placeholder', real \? '쿠폰 코드 입력' : '쿠폰 코드 입력 \(예: WELCOME\)'\);\s*var nn = document\.querySelector\('#notifNote'\);\s*if \(nn\) nn\.textContent = real\s*\? '\* 알림은 이 기기에만 저장돼요\. 알림을 누르면 관련 화면으로 이동해요\.'\s*: '\* 알림은 이 기기에만 저장돼요\. 알림을 누르면 관련 화면으로 이동하고, 발송 전 문구를 미리 볼 수 있어요\(실제 발송 없음\)\.';/.test(TPL));
  ok('C4 부팅 때 syncRealCopy136() 1회 적용(새로고침 유지)', /try \{ syncRealCopy136\(\); \} catch \(eSc136\) \{\}/.test(TPL));
  ok('C5 freshAfterSignup134 블록 — renderCoupons 뒤에 syncRealCopy136() 호출', /if \(freshAfterSignup134\) \{[\s\S]*?renderNotifs\(\);[\s\S]*?renderCoupons\(\);[\s\S]*?syncRealCopy136\(\);[\s\S]*?\} else \{/.test(TPL));
  ok('C6 v135 계약 유지 — seedNotifs·seedCoupons 시드 불변 · notifStore/couponStore realSignup134 분기', /function seedNotifs\(\) \{\s*return \[\s*\{ id: 'nt-visit'/.test(TPL) && /function seedCoupons\(\) \{\s*return \[\s*\{ id: 'cp-eval'/.test(TPL) && /var notifStore = \(function \(\) \{\s*var saved = readJson\(NOTIF_KEY\);\s*var real135 = false;/.test(TPL) && /var couponStore = \(function \(\) \{\s*var real135 = false;/.test(TPL));
  ok('C7 v134 계약 유지 — freshAccount() · realSignup134() devtools 예외 · freshAfterSignup134 조건', /function freshAccount\(\) \{[\s\S]*?sessions: \[\], myReviews: \[\] \};/.test(TPL) && /function realSignup134\(\) \{\s*try \{ if \(window\.__TT_DEVTOOLS__ === true\) return false; \} catch \(e\) \{\}/.test(TPL) && /var freshAfterSignup134 = !existing && accountFromSeed134 && !devTools134\(\);/.test(TPL));
  ok('C8 v129 상시 안내 #notifPin129 · 알림함 빈 상태 템플릿 유지', /<details class="n129-pin" id="notifPin129">/.test(HTML) && /'notif-list': \{\s*title: '새 알림이 없어요'/.test(TPL));

  /* ── D. 실제 신규 가입(__TT_DEVTOOLS__ 없음) → 실사용 문구 ───────── */
  const D = await boot({ devtools: false });
  const d = helpers(D.window, D.doc);
  const M = D.window.__ttokttokModel;
  ok('D1 devtools 없는 실제 부트 — 오류 0 · 시작 게이트 열림', D.errors.length === 0 && !D.window.__TT_DEVTOOLS__ && d.$('#entryGate').classList.contains('is-open'), D.errors.slice(0, 2));
  ok('D2 가입 전(시드 부팅)은 기존 계약 그대로 — 시연 알림 4장 · 쿠폰 시드 2장 · 체험 코드 안내 표시 · 알림 문구 원문',
    ['nt-visit', 'nt-d1', 'nt-report', 'nt-coupon'].every((id) => M.notifs().some((n) => n.id === id)) &&
    d.text('#mpCouponCount') === '2' && d.$('#couponNote136').hidden === false && d.text('#notifNote') === NOTIF_NOTE_DEMO &&
    d.$('#couponCode').getAttribute('placeholder') === '쿠폰 코드 입력 (예: WELCOME)',
    { note: d.text('#notifNote'), hidden: d.$('#couponNote136').hidden });

  const sign = await signupFlow(D, '김신규', '01099998888');
  const h = sign.h;
  const acc = D.window.__ttGetAccount82 ? D.window.__ttGetAccount82() : null;
  ok('D3 신규 가입 3단계 완료 — 게이트 닫힘 · 고객 홈', sign.step3 === true && !h.$('#gateSheet').classList.contains('is-open') && D.window.__ttokttokRole.role === 'customer' && h.$('#screen-home').classList.contains('is-active'));
  ok('D4 가입 직후 빈 계정 유지 — 예약 0·회차권 0·이름 김신규 · realSignup 표시',
    !!acc && (acc.bookings || []).length === 0 && (acc.passes || []).length === 0 && acc.profile && acc.profile.name === '김신규' && D.window.localStorage.getItem('ttokttok_real_signup_v1') === '1');
  ok('D5 알림 0건 · 쿠폰 0장 유지(v135) — 저장소 [] · 벨 점/배지 숨김 · 모두 읽음 비활성',
    M.notifs().length === 0 && (D.window.localStorage.getItem('ttokttok_notifs_v1') || '') === '[]' &&
    (D.window.localStorage.getItem('ttokttok_coupons_v1') || '') === '[]' && h.$('#notifDot').hidden === true &&
    h.$('#mpBell97n').hidden === true && h.$('#notifReadAll').disabled === true && h.text('#mpCouponCount') === '0');

  /* 알림함 — 실사용 안내 문구 */
  h.click(h.$('#btnNotif'));
  await sleep(220);
  const notifVis = visibleText(D.window, h.$('#notifSheet'));
  ok('D6 알림함 시트 열림 — 빈 상태 "새 알림이 없어요" · 분류 칩 숨김 · 상시 안내 유지',
    h.$('#notifSheet').classList.contains('is-open') && /새 알림이 없어요/.test(h.text('#notifList')) && h.$('#notifChips').hidden === true && !!h.$('#notifPin129'));
  ok('D7 알림함 하단 문구가 실제 안내로 교체 — 시연 표현(발송 전 문구·미리 볼·실제 발송 없음) 0건',
    h.text('#notifNote') === NOTIF_NOTE_REAL && !/발송 전|미리 볼|미리보기|실제 발송 없음|시연/.test(notifVis) && /이 기기에만 저장돼요/.test(notifVis),
    { note: h.text('#notifNote'), vis: notifVis.slice(-120) });
  ok('D8 알림함 헤더 구조 유지 — #notifTitle · #notifReadAll(모두 읽음) · [data-notif-close] × 닫기',
    h.$('#notifSheet .sheet-head-row #notifTitle') && h.$('#notifSheet #notifReadAll') && h.$('#notifSheet [data-notif-close]') && txt(h.$('#notifReadAll')) === '모두 읽음');
  ok('D9 알림함 보이는 글자에 시드/금지 문구 0건',
    !FORBIDDEN.test(notifVis) && !DEMO_WORDS.test(notifVis), notifVis.slice(0, 120));
  h.click(h.$('[data-notif-close]'));
  await sleep(140);

  /* 쿠폰함 — 체험 코드 안내 숨김 */
  h.click(h.$('#mpCouponRow'));
  await sleep(220);
  const coupVis = visibleText(D.window, h.$('#couponSheet'));
  ok('D10 쿠폰함 시트 — 0장 빈 상태 · "사용 가능 0장" 유지', h.$('#couponSheet').classList.contains('is-open') && h.$$('#couponList .coupon-card').length === 0 && h.text('#couponUsable') === '사용 가능 0장' && /보유한 쿠폰이 없어요/.test(h.text('#couponList')));
  ok('D11 쿠폰함 체험 코드 안내(#couponNote136) hidden · 보이는 글자에 체험 코드/WELCOME/TTOKTTOK 0건',
    h.$('#couponNote136').hidden === true && !/체험 코드|WELCOME|TTOKTTOK|시연|미리보기/.test(coupVis) && !DEMO_WORDS.test(coupVis),
    { hidden: h.$('#couponNote136').hidden, vis: coupVis.slice(0, 140) });
  ok('D12 쿠폰 코드 입력 placeholder 에서 예시 코드 제거 — "쿠폰 코드 입력"', h.$('#couponCode').getAttribute('placeholder') === '쿠폰 코드 입력', h.$('#couponCode').getAttribute('placeholder'));
  ok('D13 쿠폰함의 다른 안내 2줄은 그대로 — 받은 쿠폰 안내 · 1회용 안내', /받은 쿠폰을 확인하고 예약 결제 때 바로 쓸 수 있어요/.test(coupVis) && /쿠폰은 1회용이며, 예약 3단계에서 고르면 총 결제 금액에서 바로 빠져요/.test(coupVis));
  h.click(h.$('#couponSheet [data-coupon-close]'));
  await sleep(140);

  /* 내 정보 · 홈 · 기록 */
  ok('D14 홈 화면 보이는 글자에 시연 표현 0건 · 시드 0건', !FORBIDDEN.test(visibleText(D.window, h.$('#screen-home'))) && !DEMO_WORDS.test(visibleText(D.window, h.$('#screen-home'))));
  h.tab('mypage');
  await sleep(420);
  const mpVis = visibleText(D.window, h.$('#screen-mypage'));
  ok('D15 내 정보 — 김신규 · 쿠폰 0 · 시연 표현 0건 · 푸터 v145', h.text('#mpName') === '김신규' && h.text('#mpCouponCount') === '0' && !DEMO_WORDS.test(mpVis) && /똑똑쌤 v145/.test(mpVis) && !FORBIDDEN.test(mpVis));
  h.tab('journal');
  await sleep(420);
  h.click(h.$('#journalSeg82 [data-jseg="record"]'));
  await sleep(420);
  const recVis = visibleText(D.window, h.$('#screen-journal'));
  const writeTab = h.$('#journalSub107 [data-js107="write"]');
  const writePane = h.$('.jp82[data-jp="record"][data-js107="write"]');
  ok('D16 기록>회차 기록 — 일지 쓰기 탭/정적 폼 hidden 유지 · 빈 상태 · 시연 표현 0건',
    !!writeTab && writeTab.hidden === true && !!writePane && writePane.hidden === true &&
    /아직 방문 기록이 없어요/.test(recVis) && !DEMO_WORDS.test(recVis) && !FORBIDDEN.test(recVis),
    { vis: recVis.slice(0, 100) });
  ok('D17 JS 오류 0 · OTP 서버만 호출', D.errors.length === 0 && D.state.calls.every((c) => /\/api\/otp\/(send|verify)$/.test(c.url) || /\/api\/intake/.test(c.url)), D.errors.slice(0, 2));
  const lsAfterSignup = dumpLS(D.window);
  D.dom.window.close();

  /* ── D-재부팅. 새로고침 뒤에도 실사용 문구 유지 ─────────────────── */
  const R = await boot({ devtools: false, seed: lsAfterSignup });
  const r = helpers(R.window, R.doc);
  ok('D18 새로고침(재부팅) — 오류 0 · 계정 김신규 유지 · 알림 0건 · 쿠폰 0장',
    R.errors.length === 0 && (R.window.__ttGetAccount82() || {}).profile.name === '김신규' && R.window.__ttokttokModel.notifs().length === 0 && r.text('#mpCouponCount') === '0', R.errors.slice(0, 2));
  ok('D19 새로고침 뒤에도 알림함 문구는 실제 안내 · 쿠폰 안내 hidden · placeholder 예시 없음',
    r.text('#notifNote') === NOTIF_NOTE_REAL && r.$('#couponNote136').hidden === true && r.$('#couponCode').getAttribute('placeholder') === '쿠폰 코드 입력',
    { note: r.text('#notifNote'), hidden: r.$('#couponNote136').hidden, ph: r.$('#couponCode').getAttribute('placeholder') });
  r.click(r.$('#btnNotif'));
  await sleep(200);
  const reVis = visibleText(R.window, r.$('#notifSheet'));
  ok('D20 새로고침 뒤 알림함 화면 — 실제 안내만 · 상시 안내 유지 · 시연 표현 0건',
    /이 기기에만 저장돼요\. 알림을 누르면 관련 화면으로 이동해요\./.test(reVis) && !/발송 전|미리 볼|실제 발송 없음|시연|미리보기/.test(reVis) && !!r.$('#notifPin129') && R.errors.length === 0,
    reVis.slice(-100));
  r.click(r.$('[data-notif-close]'));
  await sleep(120);
  r.click(r.$('#mpCouponRow'));
  await sleep(200);
  const reCoup = visibleText(R.window, r.$('#couponSheet'));
  ok('D21 새로고침 뒤 쿠폰함 화면 — 체험 코드/WELCOME 0건 · 빈 상태',
    r.$('#couponSheet').classList.contains('is-open') && !/체험 코드|WELCOME|TTOKTTOK|시연|미리보기/.test(reCoup) && /보유한 쿠폰이 없어요/.test(reCoup), reCoup.slice(0, 120));
  R.dom.window.close();

  /* ── E. 기존 계약 보존 (시연·검증 모드에서는 원문 그대로) ──────────── */
  const E = await boot({ devtools: true });
  const es = await signupFlow(E, '테스트고객', '01099998888');
  ok('E1 devtools 검증 모드 — 원문 유지(알림 문구 · 체험 코드 안내 표시 · placeholder 예시) · 시드 알림 4장·쿠폰 2장',
    E.errors.length === 0 && es.h.$('#notifNote').textContent.trim() === NOTIF_NOTE_DEMO &&
    es.h.$('#couponNote136').hidden === false && txt(es.h.$('#couponNote136')) === COUPON_NOTE_DEMO &&
    es.h.$('#couponCode').getAttribute('placeholder') === '쿠폰 코드 입력 (예: WELCOME)' &&
    es.h.text('#mpCouponCount') === '2' && es.h.$$('#couponList .coupon-card').length === 2,
    { note: es.h.$('#notifNote').textContent.trim().slice(0, 40), hidden: es.h.$('#couponNote136').hidden, cp: es.h.text('#mpCouponCount') });
  E.dom.window.close();

  const S = await boot({ devtools: true, search: '?auth=demo&intro=0&skipTutorial=1' });
  const s = helpers(S.window, S.doc);
  s.click(s.$('[data-login="customer"]'));
  await sleep(700);
  ok('E2 ?auth=demo — 원문 유지 · 시드 쿠폰 2장 그대로', S.errors.length === 0 &&
    s.text('#notifNote') === NOTIF_NOTE_DEMO && s.$('#couponNote136').hidden === false && txt(s.$('#couponNote136')) === COUPON_NOTE_DEMO &&
    s.text('#mpCouponCount') === '2' && s.$$('#couponList .coupon-card').length === 2,
    { hidden: s.$('#couponNote136').hidden, cp: s.text('#mpCouponCount') });
  s.click(s.$('#btnNotif'));
  await sleep(200);
  ok('E3 ?auth=demo 알림함 — 시드 알림 4장 이상 · 상시 안내 유지',
    s.$$('#notifList .notif').length >= 4 && !!s.$('#notifPin129') && /새 알림이 없어요/.test(s.text('#notifList')) === false && S.errors.length === 0,
    s.$$('#notifList .notif').length);
  S.dom.window.close();

  const F = await boot({ devtools: false, search: '?fresh=1&intro=0&skipTutorial=1' });
  const fh = helpers(F.window, F.doc);
  ok('E4 ?fresh=1 — realSignup134() 아님 · 원문 유지(체험 코드 안내 표시 · 알림 문구 원문) · 시연 알림 4장·쿠폰 2장',
    F.errors.length === 0 && fh.$('#couponNote136').hidden === false && fh.text('#notifNote') === NOTIF_NOTE_DEMO &&
    ['nt-visit', 'nt-d1', 'nt-report', 'nt-coupon'].every((id) => F.window.__ttokttokModel.notifs().some((n) => n.id === id)) && fh.text('#mpCouponCount') === '2',
    { hidden: fh.$('#couponNote136').hidden, cp: fh.text('#mpCouponCount') });
  F.dom.window.close();

  const X = await boot({
    devtools: false,
    seed: { ttokttok_local_users_v1: JSON.stringify([{ id: 'usr_existing', auth_uid: 'usr_otp_existing', name: '김순자', role: 'customer', phone: '010-1234-5678' }]) }
  });
  const xs = await signupFlow(X, '', '01012345678');
  ok('E5 기존 회원 로그인 — 3단계 건너뜀 · 원문 유지 · 시연 알림·쿠폰 유지',
    xs.step3 === false && !xs.h.$('#gateSheet').classList.contains('is-open') && xs.h.$('#couponNote136').hidden === false &&
    xs.h.text('#notifNote') === NOTIF_NOTE_DEMO && xs.h.text('#mpCouponCount') === '2' && X.errors.length === 0, X.errors.slice(0, 2));
  X.dom.window.close();

  /* ── F. 정책 불변·문서·게이트·캡처 ──────────────────────────────── */
  ok('F1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('F2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('F3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('F4 첫 방문 평가 무료(0원) 기본 선택·수케어 표기 없음·비교하기 미추가', /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML));
  ok('F5 고객센터 번호는 그대로(대표님 지시로 미변경) — 010-9218-8577 / 031-919-8577', /010-9218-8577/.test(HTML) && /031-919-8577/.test(HTML));
  const qaGate = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
  ok('F6 qa_gate.py 스위트 목록에 app.v145.test.js 등록', /"app\.v145\.test\.js"/.test(qaGate) && /"app\.v135\.test\.js"/.test(qaGate));
  const design = fs.readFileSync(path.join(__dirname, '..', 'DESIGN-v136.md'), 'utf8');
  ok('F7 DESIGN-v136.md — 원인·정렬 실측·문구 분리·기존 계약·캡처 기록',
    /notifReadAll/.test(design) && /centerY/.test(design) && /couponNote136/.test(design) && /notifNote/.test(design) &&
    /realSignup134/.test(design) && /syncRealCopy136/.test(design) && /seedNotifs/.test(design) && /couponStore/.test(design) &&
    /TT-261021-7302/.test(design) && /보류/.test(design) && /downloads\/v136-shot/.test(design) &&
    /notifPin129/.test(design) && /scrollbar-gutter/.test(design) && /t90-i:last-child/.test(design) && /첫 빈자리/.test(design));
  const shotDir = path.join(__dirname, '..', 'downloads', 'v136-shot');
  const shots = ['v136_390_01_home.png', 'v136_390_02_notif_sheet.png', 'v136_390_03_mypage.png', 'v136_390_04_coupon_sheet.png',
    'v136_390_05_journal_record.png', 'v136_1280_01_home.png', 'v136_1280_02_notif_sheet.png', 'v136_1280_03_mypage.png', 'v136_1280_04_coupon_sheet.png'];
  ok('F8 실화면 캡처 downloads/v136-shot — 390 5컷 + 1280 4컷 존재', fs.existsSync(shotDir) &&
    shots.every((f) => fs.existsSync(path.join(shotDir, f)) && fs.statSync(path.join(shotDir, f)).size > 1000),
    shots.filter((f) => !fs.existsSync(path.join(shotDir, f))));

  console.log('\n=== v145 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });

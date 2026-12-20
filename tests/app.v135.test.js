#!/usr/bin/env node
/*
 * 똑똑쌤 v144 — 신규 가입 알림·쿠폰 시연 저장소 분리 + 잔여 시연 노출 차단 (v134 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node --max-old-space-size=2000 app.v135.test.js
 *
 * v134 에서 실제 신규 가입 계정·고객 화면의 시연 환자 데이터는 빈 상태로 바꿨지만, 기기에 공용으로
 * 심긴 시연 저장소 세 가지가 남아 있었다.
 *   1) 알림함 6건 — seedNotifs 4장(nt-visit·nt-d1·nt-report·nt-coupon) + 시연 파트너 일정에서 만든
 *      4주 재평가 고객 알림 2건(ntf-reeval-c-*) → 헤더 벨 배지 "6"
 *   2) 쿠폰함 2장 — couponStore 시드(cp-eval·cp-10000) → 내 정보 "쿠폰함 2"
 *   3) 기록 > 회차 기록의 '일지 쓰기' 하위 탭 정적 시연 폼 — 고객 화면 노출 여부 점검
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v144)와 CSS 예산(558,000자 이하 · 여유 15,000자 이상 · @media 180개 이하 · 중괄호 균형).
 *   · v137 은 CSS 를 한 글자도 늘리지 않았다(v134 와 같은 537,021자) · v138 은 모서리 토큰 수렴으로 540,176자(+2,990) · v144 파랑 별칭 통합으로 540,153자(−23). v129 C3 의 'scrollbar-gutter:stable 2개'는
 *     중복 선언이 아니라 CSS 주석 안의 같은 글자열이었다 — 주석 표기만 'scrollbar-gutter stable' 로 바꿔
 *     선언 1개(길이 동일)로 정리했다.
 *   · 실제 신규 가입(__TT_DEVTOOLS__ 없음, existing=false)을 마치면 알림 0건 · 헤더/내 정보 벨 배지 숨김 ·
 *     쿠폰 0장 · 알림/쿠폰 저장소([]) 저장, 그리고 새로고침(재부팅) 뒤에도 같은 빈 상태 유지.
 *   · 알림함을 열면 빈 상태("새 알림이 없어요") + v129 [상시 안내](#notifPin129) + 고객센터 번호는 그대로 보인다.
 *   · 쿠폰함을 열면 "보유한 쿠폰이 없어요" 빈 상태 · "사용 가능 0장".
 *   · 고객 모드 실사용 신규 가입자에게 '일지 쓰기' 하위 탭·정적 시연 폼(오늘의 운동·통증 3/10·선생님 메모 박서준)이
 *     노출되지 않는다(탭 hidden · 폼 hidden · 보이는 글자 0건).
 *   · 시드 자체(seedAccount · seedNotifs · seedCoupons · defaultSessions)는 그대로 두고, realSignup134() 경로에서만
 *     시연 데이터를 빼낸다. ?auth=demo · __TT_DEVTOOLS__ · 기존 테스트 계약은 그대로.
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
const DEMO_NOTIF_WORDS = /방문이 확정됐어요|D-1 리마인드|회복 리포트 업데이트|평가 무료 쿠폰 발급|4주 재평가 시점이에요/;
const SEED_NOTIF_IDS = ['nt-visit', 'nt-d1', 'nt-report', 'nt-coupon'];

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

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v144', metaVer === 'v144', metaVer);
  ok('A2 템플릿도 v144', /<meta name="app-version" content="v144">/.test(TPL));
  ok('A3 마이페이지 푸터 v144', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v144</.test(HTML));
  ok('A4 설정 시트 v144', /id="setVer98">똑똑쌤 v144 ·/.test(HTML));
  ok('A5 화면에 옛 표기(v134) 남지 않음', !/똑똑쌤 v134/.test(HTML) && !/똑똑쌤 v134/.test(TPL));

  /* ── B. CSS 예산·정적 계약 (v138 은 CSS 를 늘리지 않았다 · v144 는 −23자) ───────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 15,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 15000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length,
    [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
  ok('B3 @media 180개 이하', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);
  ok('B4 빈 @media 블록 없음', !/@media[^{}]*\{\s*\}/.test(STYLE));
  ok('B5 v144 CSS — v139 540,153자 − 392자(파랑 틴트·밝은 파랑 별칭 15개 + :root 공백 정리) = 540,469자', STYLE.length === 540469, STYLE.length);
  ok('B6 v129 C3 — scrollbar-gutter:stable 선언은 1개(주석 표기와 분리, 데스크톱 1024+ 블록 안)', (STYLE.slice(0, STYLE.indexOf('@media')).match(/scrollbar-gutter/g) || []).length === 0 &&
    (STYLE.match(/scrollbar-gutter:stable/g) || []).length === 1 && /scrollbar-gutter stable \*\/\.app\{scrollbar-gutter:stable\}/.test(STYLE),
    (STYLE.match(/scrollbar-gutter:stable/g) || []).length);
  ok('B7 v133 첫 빈자리 정렬 규칙 유지', STYLE.indexOf('#teacherList .t94c .t-trust90>.t90-i:last-child{align-items:flex-start;text-align:left}') !== -1);
  ok('B8 v132 시작 화면 수납 · v131 11px 바닥·1명 모드 · v128 파랑 · v129 헤더 64px · v130 전화번호 nowrap 유지',
    /@media\(max-width:430px\) and \(min-height:801px\) and \(max-height:820px\)\{#entryGate \.gate-inner\{padding-bottom:12px\}/.test(STYLE) &&
    /--fs-9:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) && /#screen-teachers\.is-solo131 #cond97\{display:none!important\}/.test(STYLE) &&
    /--blue:#3182F6/.test(STYLE) && (STYLE.match(/\.app-header\{min-height:64px\}/g) || []).length === 1 && /\.n129-tel\{white-space:nowrap\}/.test(STYLE));

  /* ── C. 분리 설계 (정적) ───────────────────────────────────────── */
  ok('C1 seedNotifs 시드 자체는 그대로 — 4장(nt-visit·nt-d1·nt-report·nt-coupon)',
    /function seedNotifs\(\) \{\s*return \[\s*\{ id: 'nt-visit'/.test(TPL) &&
    /id: 'nt-d1'/.test(TPL) && /id: 'nt-report'/.test(TPL) && /id: 'nt-coupon'/.test(TPL));
  ok('C2 seedCoupons 시드 자체는 그대로 — 2장(cp-eval·cp-10000)',
    /function seedCoupons\(\) \{\s*return \[\s*\{ id: 'cp-eval'/.test(TPL) && /id: 'cp-10000'/.test(TPL));
  ok('C3 시연 알림 id 판별(seedNotifId135) — 실제 신규 가입 알림함 초기화에만 사용',
    /function seedNotifId135\(id\) \{\s*var s = String\(id \|\| ''\);\s*return s === 'nt-visit' \|\| s === 'nt-d1' \|\| s === 'nt-report' \|\| s === 'nt-coupon';\s*\}/.test(TPL));
  ok('C4 notifStore 초기화 — realSignup134() 이면 시드로 채우지 않고 빈 배열(저장된 실제 알림만 남김)',
    /var notifStore = \(function \(\) \{\s*var saved = readJson\(NOTIF_KEY\);\s*var real135 = false;\s*try \{ real135 = realSignup134\(\); \} catch \(eNr135\) \{\}\s*if \(real135\) \{\s*\/\* v135[\s\S]*?\*\/\s*return \(Array\.isArray\(saved\) \? saved : \[\]\)\.filter\(function \(n\) \{\s*return n && n\.id && n\.title && !seedNotifId135\(n\.id\);/.test(TPL) &&
    /if \(!Array\.isArray\(saved\) \|\| !saved\.length\) saved = seedNotifs\(\);/.test(TPL));
  ok('C5 couponStore 초기화 — realSignup134() 이면 seedCoupons() 대신 빈 배열 · 시연 쿠폰 id 제외',
    /var couponStore = \(function \(\) \{\s*var real135 = false;\s*try \{ real135 = realSignup134\(\); \} catch \(eCp135\) \{\}\s*var saved = readJson\(COUPON_KEY\);\s*if \(!Array\.isArray\(saved\)\) saved = real135 \? \[\] : seedCoupons\(\);\s*if \(real135\) saved = saved\.filter\(function \(c\) \{ return !\(c && \(c\.id === 'cp-eval' \|\| c\.id === 'cp-10000'\)\); \}\);/.test(TPL));
  ok('C6 syncReevalNotifs — 실제 신규 가입 고객은 시연 파트너 일정(teacherReevalAlerts)이 아닌 고객 자신의 기록(customerReevalAlerts)만 본다',
    /var real135 = false;\s*try \{ real135 = realSignup134\(\); \} catch \(eR135\) \{\}\s*var alerts = real135 \? customerReevalAlerts\(\) : teacherReevalAlerts\(\);/.test(TPL) &&
    /if \(!real135 && notiAllowed118\('remind'\) && !notifStore\.some/.test(TPL));
  ok('C7 ttFinishLogin(freshAfterSignup134) — 시연 알림·쿠폰 저장소를 비우고 빈 상태를 저장·렌더한다',
    /if \(freshAfterSignup134\) \{[\s\S]*?saveAccount\(\);[\s\S]*?notifStore\.length = 0; saveJson\(NOTIF_KEY, notifStore\);[\s\S]*?couponStore\.length = 0; saveJson\(COUPON_KEY, couponStore\);[\s\S]*?renderNotifs\(\);[\s\S]*?renderCoupons\(\);[\s\S]*?\} else \{/.test(TPL) &&
    /try \{ SafeStorage\.setItem\(REAL_SIGNUP134_KEY, '1'\); \} catch \(eK134\) \{\}\s*saveAccount\(\);/.test(TPL));
  ok('C8 renderNotifs — 알림이 0건이면 분류 칩(#notifChips)도 감춘다(빈 상태 깔끔)',
    /if \(chips\) \{ chips\.innerHTML = notifChipsHtml\('customer', counts\); chips\.hidden = !list\.length; \}/.test(TPL));
  ok('C9 v129 상시 안내 #notifPin129 · #notifList 빈 상태 템플릿 그대로',
    /<details class="n129-pin" id="notifPin129">/.test(HTML) && /'notif-list': \{\s*title: '새 알림이 없어요'/.test(TPL) &&
    /'coupons': \{\s*title: '보유한 쿠폰이 없어요'/.test(TPL));
  ok('C10 v134 계약 유지 — freshAccount() sessions: [] · freshAfterSignup134 조건 · realSignup134() devtools 예외',
    /function freshAccount\(\) \{[\s\S]*?sessions: \[\], myReviews: \[\] \};/.test(TPL) &&
    /var freshAfterSignup134 = !existing && accountFromSeed134 && !devTools134\(\);/.test(TPL) &&
    /function realSignup134\(\) \{\s*try \{ if \(window\.__TT_DEVTOOLS__ === true\) return false; \} catch \(e\) \{\}/.test(TPL));

  /* ── D. 실제 신규 가입(__TT_DEVTOOLS__ 없음) → 빈 알림·쿠폰 ───────── */
  const D = await boot({ devtools: false });
  const d = helpers(D.window, D.doc);
  const M = D.window.__ttokttokModel;
  ok('D1 devtools 없는 실제 부트 — 오류 0 · TEST_MODE 꺼짐 · 시작 게이트 열림',
    D.errors.length === 0 && !D.window.__TT_DEVTOOLS__ && D.window.__ttTestConsole79.on() === false &&
    d.$('#entryGate').classList.contains('is-open'), D.errors.slice(0, 2));
  const preNotifs = M.notifs();
  ok('D2 가입 전(시드 부팅) 시연 계약 유지 — seedNotifs 4장 존재 · 벨 배지 표시 · 쿠폰 시드 2장',
    SEED_NOTIF_IDS.every((id) => preNotifs.some((n) => n.id === id)) &&
    d.$('#notifDot').hidden === false && d.text('#notifDot') !== '0' &&
    d.text('#mpCouponCount') === '2' && d.$$('#couponList .coupon-card').length === 2,
    { ids: preNotifs.map((n) => n.id), dot: d.text('#notifDot'), cp: d.text('#mpCouponCount') });

  const sign = await signupFlow(D, '김신규', '01099998888');
  const h = sign.h;
  const acc = D.window.__ttGetAccount82 ? D.window.__ttGetAccount82() : null;
  ok('D3 신규 가입 3단계를 지나 가입 완료 — 게이트 닫힘·고객 홈',
    sign.step3 === true && !h.$('#gateSheet').classList.contains('is-open') &&
    D.window.__ttokttokRole.role === 'customer' && h.$('#screen-home').classList.contains('is-active'),
    { step3: sign.step3, open: h.$('#gateSheet').classList.contains('is-open') });
  ok('D4 가입 직후 계정은 v134 대로 빈 계정 — 예약 0·회차권 0·시드 회차 0·이름 김신규',
    !!acc && (acc.bookings || []).length === 0 && (acc.passes || []).length === 0 && (acc.sessions || []).length === 0 &&
    acc.profile && acc.profile.name === '김신규');
  ok('D5 가입 직후 알림 0건 — notifStore 비었고 저장소(ttokttok_notifs_v1)도 [] · 재평가 시연 알림도 0건',
    M.notifs().length === 0 && (D.window.localStorage.getItem('ttokttok_notifs_v1') || '') === '[]' && M.notifs().every((n) => !/^nt-|^ntf-reeval-/.test(String(n.id || ''))),
    { n: M.notifs().length, raw: D.window.localStorage.getItem('ttokttok_notifs_v1') });
  ok('D6 헤더 벨 점(#notifDot)·내 정보 벨 배지(#mpBell97n) 숨김 · 모두 읽음 비활성',
    h.$('#notifDot').hidden === true && h.$('#notifDot').textContent === '0' &&
    h.$('#mpBell97n').hidden === true && h.$('#notifReadAll').disabled === true,
    { dot: [h.$('#notifDot').hidden, h.$('#notifDot').textContent], mp: [h.$('#mpBell97n').hidden, h.$('#mpBell97n').textContent] });
  ok('D7 가입 직후 쿠폰 0장 — 저장소(ttokttok_coupons_v1) [] · 내 정보 쿠폰 배지 "0"',
    (D.window.localStorage.getItem('ttokttok_coupons_v1') || '') === '[]' && h.text('#mpCouponCount') === '0' &&
    h.$$('#couponList .coupon-card').length === 0, { raw: D.window.localStorage.getItem('ttokttok_coupons_v1'), badge: h.text('#mpCouponCount') });
  ok('D8 홈 화면에 시연 알림/쿠폰 문구 0건 · 시드 0건 · JS 오류 0',
    !FORBIDDEN.test(visibleText(D.window, h.$('#screen-home'))) && !DEMO_NOTIF_WORDS.test(visibleText(D.window, h.$('#screen-home'))) && D.errors.length === 0,
    D.errors.slice(0, 3));

  /* 알림 시트 — 빈 상태 + 상시 안내 */
  h.click(h.$('#btnNotif'));
  await sleep(220);
  ok('D9 헤더 벨 클릭 → 알림함 시트 열림 · 알림 0건(빈 상태 "새 알림이 없어요") · 분류 칩 숨김',
    h.$('#notifSheet').classList.contains('is-open') && h.$$('#notifList .notif').length === 0 &&
    /새 알림이 없어요/.test(h.text('#notifList')) && /방문 일정·리포트·정산 소식이 생기면/.test(h.text('#notifList')) &&
    h.$('#notifChips').hidden === true, { open: h.$('#notifSheet').classList.contains('is-open'), rows: h.$$('#notifList .notif').length });
  ok('D10 알림함에 시연 알림 0건(방문 확정·리마인드·리포트·쿠폰·4주 재평가 문구 없음)',
    !DEMO_NOTIF_WORDS.test(h.text('#notifList')) && !FORBIDDEN.test(visibleText(D.window, h.$('#notifList'))));
  ok('D11 v129 [상시 안내] #notifPin129 그대로 — 접힘 · 취소·환불 규정 · 첫 방문 평가 무료 · 고객센터 번호',
    !!h.$('#notifPin129') && h.$('#notifPin129').open === false &&
    /상시 안내/.test(h.text('#notifPin129')) && /취소·환불 규정 · 첫 방문 평가 무료 안내/.test(h.text('#notifPin129')) &&
    /방문 24시간 전 100% · 이내 50% 환불/.test(h.text('#notifPin129')) && /010-9218-8577/.test(h.text('#notifPin129')));
  ok('D12 알림함 보이는 글자에 시드 0건 · 상시 안내가 목록보다 위(시트 맨 위)',
    !FORBIDDEN.test(visibleText(D.window, h.$('#notifSheet'))) &&
    (function () { const a = h.$('#notifPin129'), b = h.$('#notifList'); return !!(a.compareDocumentPosition(b) & D.window.Node.DOCUMENT_POSITION_FOLLOWING); })());
  h.click(h.$('[data-notif-close]'));
  await sleep(140);

  /* 쿠폰함 — 0장 빈 안내 */
  h.click(h.$('#mpCouponRow'));
  await sleep(220);
  ok('D13 쿠폰함 시트 — 0장 · "사용 가능 0장" · 빈 상태 "보유한 쿠폰이 없어요" · 시연 쿠폰 0건',
    h.$('#couponSheet').classList.contains('is-open') && h.$$('#couponList .coupon-card').length === 0 &&
    h.text('#couponUsable') === '사용 가능 0장' && /보유한 쿠폰이 없어요/.test(h.text('#couponList')) &&
    !/첫 1:1 방문 평가 무료|10,000원 할인/.test(h.text('#couponList')) && h.text('#mpCouponCount') === '0',
    { usable: h.text('#couponUsable'), list: h.text('#couponList').slice(0, 80), badge: h.text('#mpCouponCount') });
  h.click(h.$('#couponSheet [data-coupon-close]'));
  await sleep(140);

  /* 내 정보 */
  h.tab('mypage');
  await sleep(420);
  ok('D14 내 정보 — 김신규·이용내역 0회·회차권 0회·평가·동의 0회·쿠폰 배지 0 · 벨 배지 숨김',
    h.text('#mpName') === '김신규' && h.text('#mpBookCount') === '0' && h.text('#mpPassLeft') === '0' &&
    h.text('#mpRec100State') === '0회 · 서명 전' && h.text('#mpCouponCount') === '0' && h.$('#mpBell97n').hidden === true);
  ok('D15 내 정보에 시드 0건', !FORBIDDEN.test(visibleText(D.window, h.$('#screen-mypage'))) && !DEMO_NOTIF_WORDS.test(visibleText(D.window, h.$('#screen-mypage'))));

  /* 기록 > 회차 기록 — 고객 화면에 '일지 쓰기' 하위 탭·정적 시연 폼 노출 0건 */
  h.tab('journal');
  await sleep(420);
  h.click(h.$('#journalSeg82 [data-jseg="record"]'));
  await sleep(420);
  const writeTab = h.$('#journalSub107 [data-js107="write"]');
  const writePane = h.$('.jp82[data-jp="record"][data-js107="write"]');
  const recVis = visibleText(D.window, h.$('#screen-journal'));
  ok('D16 기록>회차 기록 — 고객 모드: 일지 쓰기 탭 hidden · 정적 시연 폼(오늘의 운동·통증 3/10·선생님 메모 박서준) 노출 0건',
    !!writeTab && writeTab.hidden === true && !!writePane && writePane.hidden === true &&
    !/오늘의 운동|오늘의 통증|선생님 메모|3\s*\/\s*10|박서준/.test(recVis) && !FORBIDDEN.test(recVis),
    { tabHidden: writeTab && writeTab.hidden, paneHidden: writePane && writePane.hidden, vis: recVis.slice(0, 120) });
  ok('D17 회차 기록 읽기 화면 — 빈 상태(회복 타임라인 "아직 방문 기록이 없어요") · JS 오류 0',
    /아직 방문 기록이 없어요/.test(recVis) && D.errors.length === 0, { errs: D.errors.slice(0, 2) });
  ok('D18 OTP 서버만 불렀다(사용자·동의는 기기 저장)',
    D.state.calls.every((c) => /\/api\/otp\/(send|verify)$/.test(c.url) || /\/api\/intake/.test(c.url)) &&
    D.state.calls.filter((c) => /\/api\/otp\/verify$/.test(c.url)).length === 1);
  const lsAfterSignup = dumpLS(D.window);
  D.dom.window.close();

  /* ── D-재부팅. 새로고침 뒤에도 빈 알림·쿠폰 유지 ─────────────────── */
  const R = await boot({ devtools: false, seed: lsAfterSignup });
  const r = helpers(R.window, R.doc);
  const RM = R.window.__ttokttokModel;
  ok('D19 새로고침(재부팅) — 오류 0 · 계정 김신규·예약 0 유지 · realSignup 표시 유지',
    R.errors.length === 0 && (R.window.__ttGetAccount82() || {}).profile.name === '김신규' && (R.window.__ttGetAccount82().bookings || []).length === 0 &&
    R.window.localStorage.getItem('ttokttok_real_signup_v1') === '1', R.errors.slice(0, 2));
  ok('D20 새로고침 뒤에도 알림 0건 — 시드 재생성 없음 · 벨 점/배지 숨김 · 모두 읽음 비활성',
    RM.notifs().length === 0 && r.$('#notifDot').hidden === true && r.$('#mpBell97n').hidden === true && r.$('#notifReadAll').disabled === true,
    { n: RM.notifs().length, dot: r.$('#notifDot').hidden, mp: r.$('#mpBell97n').hidden });
  ok('D21 새로고침 뒤에도 쿠폰 0장 — 배지 "0" · 쿠폰함 열면 빈 상태 "사용 가능 0장"',
    r.text('#mpCouponCount') === '0' && r.$$('#couponList .coupon-card').length === 0 &&
    (R.window.localStorage.getItem('ttokttok_coupons_v1') || '') === '[]');
  r.click(r.$('#btnNotif'));
  await sleep(200);
  ok('D22 새로고침 뒤 알림함 — "새 알림이 없어요" 빈 상태 · [상시 안내] #notifPin129 유지 · 시연 알림 0건',
    r.$('#notifSheet').classList.contains('is-open') && r.$$('#notifList .notif').length === 0 &&
    /새 알림이 없어요/.test(r.text('#notifList')) && !!r.$('#notifPin129') && /상시 안내/.test(r.text('#notifPin129')) &&
    !DEMO_NOTIF_WORDS.test(r.text('#notifList')));
  r.click(r.$('[data-notif-close]'));
  await sleep(120);
  r.click(r.$('#mpCouponRow'));
  await sleep(200);
  ok('D23 새로고침 뒤 쿠폰함 — 0장 빈 안내 · "사용 가능 0장"',
    r.$('#couponSheet').classList.contains('is-open') && r.text('#couponUsable') === '사용 가능 0장' &&
    r.$$('#couponList .coupon-card').length === 0 && /보유한 쿠폰이 없어요/.test(r.text('#couponList')) && R.errors.length === 0,
    { usable: r.text('#couponUsable'), errs: R.errors.slice(0, 2) });
  R.dom.window.close();

  /* ── E. 기존 계약 보존 (시연·검증 모드) ──────────────────────────── */
  /* E1. 개발 도구(__TT_DEVTOOLS__) 가입 — 시드 계정 유지(v61·v134 계약) + 알림·쿠폰 시드도 그대로 */
  const E = await boot({ devtools: true });
  const es = await signupFlow(E, '테스트고객', '01099998888');
  const eM = E.window.__ttokttokModel;
  const eAcc = E.window.__ttGetAccount82 ? E.window.__ttGetAccount82() : null;
  ok('E1 devtools 검증 모드 가입 — 시드 계정 유지 · 시드 알림 4장·쿠폰 2장 그대로(기존 계약)',
    es.h.$('#gateSheet').classList.contains('is-open') === false && E.window.__ttokttokRole.role === 'customer' &&
    !!eAcc && (eAcc.bookings || []).some((b) => b.no === 'TT-261021-7302') && eAcc.profile.name === '테스트고객' &&
    SEED_NOTIF_IDS.every((id) => eM.notifs().some((n) => n.id === id)) && es.h.text('#mpCouponCount') === '2' &&
    es.h.$$('#couponList .coupon-card').length === 2, { n: eM.notifs().length, cp: es.h.text('#mpCouponCount') });
  ok('E2 devtools 검증 모드 오류 0 · 벨 배지 표시(숨김 아님)', E.errors.length === 0 && es.h.$('#notifDot').hidden === false,
    { errs: E.errors.slice(0, 2), dot: es.h.$('#notifDot').hidden });
  E.dom.window.close();

  /* E3. ?auth=demo 시드 데모 로그인(v133 D·v134 E9 계약) — 시드 계정·알림·쿠폰 그대로 */
  const S = await boot({ devtools: true, search: '?auth=demo&intro=0&skipTutorial=1' });
  const s = helpers(S.window, S.doc);
  s.click(s.$('[data-login="customer"]'));
  await sleep(700);
  const sAcc = S.window.__ttGetAccount82 ? S.window.__ttGetAccount82() : null;
  const sM = S.window.__ttokttokModel;
  ok('E3 ?auth=demo — 시드 계정(TT-261021-7302·박서준·8회권 5회·시드 회차 2건) · 시드 알림 4장 · 쿠폰 2장 그대로',
    !!sAcc && (sAcc.bookings || []).some((b) => b.no === 'TT-261021-7302' && b.teacher === '박서준 선생님') &&
    (sAcc.passes || []).some((p) => p.name === '8회권' && p.remaining === 5) && (sAcc.sessions || []).length === 2 &&
    SEED_NOTIF_IDS.every((id) => sM.notifs().some((n) => n.id === id)) && s.text('#mpCouponCount') === '2' &&
    s.$$('#couponList .coupon-card').length === 2 && S.errors.length === 0,
    { n: sM.notifs().length, cp: s.text('#mpCouponCount') });
  s.click(s.$('#btnNotif'));
  await sleep(200);
  ok('E4 ?auth=demo 알림함 — 시드 4장 + 분류 칩 4개 그대로 · 상시 안내 유지',
    s.$$('#notifList .notif').length >= 4 && s.$$('#notifChips [data-notif-cat]').length === 4 && s.$('#notifChips').hidden === false &&
    !!s.$('#notifPin129') && /새 알림이 없어요/.test(s.text('#notifList')) === false);
  S.dom.window.close();

  /* E5. ?fresh=1 모드 — realSignup134() 전이라 기존처럼 시연 알림·쿠폰 유지(기존 계약) */
  const F = await boot({ devtools: false, search: '?fresh=1&intro=0&skipTutorial=1' });
  const FM = F.window.__ttokttokModel;
  const fAcc = F.window.__ttGetAccount82 ? F.window.__ttGetAccount82() : null;
  ok('E5 ?fresh=1 — 빈 계정 유지 + 시연 알림·쿠폰은 기존 그대로(realSignup134() 아님)',
    !!fAcc && (fAcc.bookings || []).length === 0 && (fAcc.passes || []).length === 0 &&
    SEED_NOTIF_IDS.every((id) => FM.notifs().some((n) => n.id === id)) &&
    helpers(F.window, F.doc).text('#mpCouponCount') === '2' && F.errors.length === 0, F.errors.slice(0, 2));
  F.dom.window.close();

  /* E6. 기존 회원(existing=true) 로그인 — 시드 계정·시연 알림·쿠폰 유지 */
  const X = await boot({
    devtools: false,
    seed: { ttokttok_local_users_v1: JSON.stringify([{ id: 'usr_existing', auth_uid: 'usr_otp_existing', name: '김순자', role: 'customer', phone: '010-1234-5678' }]) }
  });
  const xs = await signupFlow(X, '', '01012345678');
  const xAcc = X.window.__ttGetAccount82 ? X.window.__ttGetAccount82() : null;
  ok('E6 기존 회원 로그인 — 3단계 건너뜀 · 시드 계정 유지 · 시연 알림·쿠폰 유지',
    xs.step3 === false && !xs.h.$('#gateSheet').classList.contains('is-open') && xAcc.profile.name === '김순자' &&
    (xAcc.bookings || []).length === 3 && SEED_NOTIF_IDS.every((id) => X.window.__ttokttokModel.notifs().some((n) => n.id === id)) &&
    xs.h.text('#mpCouponCount') === '2' && X.errors.length === 0, X.errors.slice(0, 2));
  X.dom.window.close();

  /* E7. 이미 저장된 계정이 있던 기기에서 새 가입(existing=false) — realSignup134() 아님(freshAfterSignup134=false) */
  const STORED = JSON.stringify({
    profile: { name: '기존고객' }, passes: [], receipts: [], consents: [], sessions: [], myReviews: [],
    bookings: [{ id: 'my-1', no: 'MY-1', status: 'confirmed', dateIso: '2026-12-25', time: '10:00', teacher: '임현수 선생님', teacherId: 'owner', region: '파주시 야당동' }]
  });
  const Y = await boot({ devtools: false, seed: { ttokttok_account_v3: STORED } });
  const ys = await signupFlow(Y, '새이름', '01055556666');
  const yAcc = Y.window.__ttGetAccount82 ? Y.window.__ttGetAccount82() : null;
  ok('E7 저장된 계정이 있던 기기 — 새 가입에도 기존 예약 보존 · realSignup 표시 없음 · 시연 알림·쿠폰 유지',
    ys.step3 === true && !!yAcc && (yAcc.bookings || []).length === 1 && yAcc.bookings[0].no === 'MY-1' && yAcc.profile.name === '새이름' &&
    Y.window.localStorage.getItem('ttokttok_real_signup_v1') === null &&
    SEED_NOTIF_IDS.every((id) => Y.window.__ttokttokModel.notifs().some((n) => n.id === id)) && ys.h.text('#mpCouponCount') === '2' &&
    Y.errors.length === 0, Y.errors.slice(0, 2));
  Y.dom.window.close();

  /* ── F. 정책 불변·문서·게이트 ──────────────────────────────────── */
  ok('F1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('F2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('F3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('F4 첫 방문 평가 무료(0원) 기본 선택·수케어 표기 없음·비교하기 미추가', /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML));
  ok('F5 고객센터 번호는 그대로(대표님 지시로 미변경) — 010-9218-8577 / 031-919-8577', /010-9218-8577/.test(HTML) && /031-919-8577/.test(HTML));
  const qaGate = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
  ok('F6 qa_gate.py 스위트 목록에 app.v144.test.js 등록', /"app\.v144\.test\.js"/.test(qaGate) && /"app\.v134\.test\.js"/.test(qaGate));
  const design = fs.readFileSync(path.join(__dirname, '..', 'DESIGN-v136.md'), 'utf8');
  ok('F7 DESIGN-v136.md — 원인(seedNotifs·couponStore 6건/2장)·분리(realSignup134)·기존 계약·캡처 기록',
    /seedNotifs/.test(design) && /couponStore/.test(design) && /realSignup134/.test(design) && /freshAfterSignup134/.test(design) &&
    /TT-261021-7302/.test(design) && /보류/.test(design) && /downloads\/v136-shot/.test(design) &&
    /notifPin129/.test(design) && /scrollbar-gutter/.test(design) && /t90-i:last-child/.test(design) && /첫 빈자리/.test(design));
  const shotDir = path.join(__dirname, '..', 'downloads', 'v136-shot');
  const shots = ['v136_390_01_home.png', 'v136_390_02_notif_sheet.png', 'v136_390_03_mypage.png', 'v136_390_04_coupon_sheet.png', 'v136_1280_01_home.png'];
  ok('F8 실화면 캡처 downloads/v136-shot — 390 홈·알림 시트·내 정보·쿠폰함 + 1280 홈 존재',
    fs.existsSync(shotDir) && shots.every((f) => fs.existsSync(path.join(shotDir, f)) && fs.statSync(path.join(shotDir, f)).size > 1000),
    shots.filter((f) => !fs.existsSync(path.join(shotDir, f))));

  console.log('\n=== v144 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });

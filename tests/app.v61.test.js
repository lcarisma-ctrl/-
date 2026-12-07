#!/usr/bin/env node
/* 똑똑쌤 v61 — 휴대폰 문자 인증(Supabase Auth + 솔라피 훅) 로그인 · 원테이크 가입 3단계
 *
 *  이 파일은 네트워크를 실제로 부르지 않는다. window.fetch 를 가짜로 바꿔
 *  GoTrue(/auth/v1/otp · /verify · /token)와 PostgREST(/rest/v1/users · /consent_records)
 *  응답을 흉내 내고, 앱이 '무엇을 보내고 무엇을 저장하는지'를 고정한다.
 *  실제 문자 발송·세션은 tests/live_check_v61.py(라이브)와 최종 보고에서 확인한다.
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

/* ── 가짜 Supabase ───────────────────────────────────────────── */
const UID = '11111111-2222-3333-4444-555555555555';
function fakeJwt(sub) {
  const b64 = (o) => Buffer.from(JSON.stringify(o)).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  return b64({ alg: 'HS256', typ: 'JWT' }) + '.' + b64({ sub, role: 'authenticated', exp: 2000000000 }) + '.sig';
}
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
    if (/\/auth\/v1\/otp$/.test(u)) {
      if (state.otpShouldFail) return reply(500, { code: 500, error_code: 'unexpected_failure', msg: 'Unexpected status code returned from hook: 502' });
      return reply(200, {});
    }
    if (/\/auth\/v1\/verify$/.test(u)) {
      if (state.verifyShouldFail) return reply(403, { code: 403, error_code: 'otp_expired', msg: 'Token has expired or is invalid' });
      state.verifiedPhone = body.phone;
      state.verifiedToken = body.token;
      return reply(200, {
        access_token: fakeJwt(UID),
        refresh_token: 'rt_' + UID,
        token_type: 'bearer',
        expires_in: 3600,
        user: { id: UID, phone: body.phone }
      });
    }
    if (/\/auth\/v1\/token\?grant_type=refresh_token/.test(u)) {
      return reply(200, { access_token: fakeJwt(UID), refresh_token: 'rt2_' + UID, expires_in: 3600, user: { id: UID } });
    }
    if (/\/auth\/v1\/logout/.test(u)) return reply(204, undefined);
    if (/\/rest\/v1\/users/.test(u)) {
      if (method === 'POST') { state.userInsert = body; return reply(201, [Object.assign({}, body)]); }
      return reply(200, state.existingUser ? [{ id: 'usr_existing', name: '김순자', role: 'customer', phone: '010-1234-5678' }] : []);
    }
    if (/\/rest\/v1\/consent_records/.test(u)) {
      state.consentInsert = body;
      return reply(201, null);
    }
    if (/\/rest\/v1\/regions/.test(u)) return reply(200, []);
    return reply(404, { message: 'not mocked: ' + u });
  };
}

function makeDom(seed, opts) {
  const o = opts || {};
  const state = { calls: [], otpShouldFail: !!o.otpShouldFail, verifyShouldFail: !!o.verifyShouldFail, existingUser: !!o.existingUser };
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || ''),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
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

async function run() {
  /* ── 1) 메타·노출 훅 ─────────────────────────────────────── */
  ok('V61-01 meta v61', /<meta name="app-version" content="v78">/.test(HTML));
  ok('V61-02 정책 숫자 불변', /90,000/.test(HTML) && /70,000/.test(HTML) && /22\.2/.test(HTML) && /TT-261021-7302/.test(HTML));
  ok('V61-03 시크릿이 앱에 없다', !/SOLAPI|service_role|sb_secret_/.test(HTML));
  ok('V61-04 공개 설정은 똑똑쌤 프로젝트뿐', /yeysiekzdtmykumyxqog\.supabase\.co/.test(HTML) && !/service_role/.test(HTML));
  /* v68 — 첫 화면 버튼은 '예약하기'가 아니라 '시작하기' 하나다(토스식 첫 화면). */
  ok('V61-05 첫 화면 주 버튼은 시작하기', /id="gateCta"[^>]*>시작하기</.test(HTML));
  ok('V61-06 첫 화면 보조 버튼·선생님 링크 분리', /id="gateCall"/.test(HTML) && /id="gateTeacherLink"/.test(HTML));
  /* v65 · 조용한 링크는 하이버처럼 "이미 계정이 있나요? 로그인" */
  ok('V61-07 가입 버튼이 첫 화면에 없다', !/id="gateCta"[^>]*>가입/.test(HTML) && /id="gateSignupLink"[^>]*>로그인</.test(HTML));

  /* ── 2) 가입 3단계 화면 구조 ──────────────────────────────── */
  let A = makeDom();
  await boot(A.window);
  const a = helpers(A.window, A.doc);
  ok('V61-10 부트 JS 오류 0', A.errors.length === 0, A.errors.slice(0, 3).join(' | '));
  ok('V61-11 시작 게이트가 열려 있다', a.$('#entryGate').classList.contains('is-open'));
  ok('V61-12 시연 경로는 숨는다(문자 인증 모드)', a.$('#gateRoles').hidden === true && a.$('#gatePhoneBlock').hidden === true);
  a.click(a.$('#gateCta'));
  await sleep(80);
  ok('V61-13 예약하기 → 가입 시트', a.$('#gateSheet').classList.contains('is-open'));
  ok('V61-14 1단계가 먼저 보인다', a.$('#signupFlow').hidden === false &&
    a.$('#signupFlow [data-su-step="1"]').hidden === false && a.$('#signupFlow [data-su-step="2"]').hidden === true);
  ok('V61-15 한 화면 입력 칸 2개 이하', a.$$('#signupFlow [data-su-step="1"] input').length <= 2 &&
    a.$$('#signupFlow [data-su-step="2"] input').length <= 6 && a.$$('#signupFlow [data-su-step="3"] input').length <= 2);
  ok('V61-16 번호 칸 속성(숫자 키패드·전화 자동완성)', a.$('#suPhone').getAttribute('inputmode') === 'numeric' &&
    a.$('#suPhone').getAttribute('autocomplete') === 'tel');
  ok('V61-17 인증번호 칸은 one-time-code·6칸', a.$$('#suCodeBox input').length === 6 &&
    a.$('#suCodeBox input').getAttribute('autocomplete') === 'one-time-code');
  ok('V61-18 되돌릴 수 있게 시연 경로가 남아 있다', !!a.$('#gateRoles [data-login="customer"]') &&
    a.$$('#gateRoles .role-card').length === 3 && !!a.$('[data-login="demo"]'));

  /* ── 3) 1단계: 번호 검증·발송 ─────────────────────────────── */
  a.type(a.$('#suPhone'), '010');
  a.click(a.$('#suSend'));
  await sleep(30);
  ok('V61-20 짧은 번호는 보내지 않고 오류', a.$('#suPhoneErr').textContent.length > 0 &&
    a.$('#suPhone').getAttribute('aria-invalid') === 'true' && A.state.calls.filter((c) => /\/auth\/v1\/otp/.test(c.url)).length === 0);
  ok('V61-21 오류 문구는 사람 말', /010-1234-5678|확인/.test(a.$('#suPhoneErr').textContent));

  a.type(a.$('#suPhone'), '01092188577');
  a.click(a.$('#suSend'));
  await sleep(60);
  const otpCall = A.state.calls.filter((c) => /\/auth\/v1\/otp$/.test(c.url))[0];
  ok('V61-22 발송 요청은 E.164 번호로', !!otpCall && otpCall.body.phone === '+821092188577' && otpCall.body.create_user === true);
  ok('V61-23 apikey 헤더는 publishable 키', !!otpCall && /^sb_publishable_/.test(otpCall.headers.apikey));
  ok('V61-24 2단계로 이동·안내 문구', a.$('#signupFlow [data-su-step="2"]').hidden === false &&
    /8577/.test(a.text('#suCodeLead')));
  ok('V61-25 60초 재발송 잠금·남은 시간 표시', a.$('#suResend').disabled === true && /초|남은 시간/.test(a.text('#suTimer')));
  ok('V61-26 다시 받기·번호 고치기 링크', !!a.$('#suResend') && !!a.$('#suEditPhone'));
  a.click(a.$('#suEditPhone'));
  ok('V61-27 번호 고치면 1단계로', a.$('#signupFlow [data-su-step="1"]').hidden === false && a.$('#suPhone').value === '010-9218-8577');

  /* ── 4) 2단계: 인증번호 ───────────────────────────────────── */
  a.click(a.$('#suSend'));
  await sleep(40);
  const boxes = a.$$('#suCodeBox input');
  a.type(boxes[0], '1'); a.type(boxes[1], '2'); a.type(boxes[2], '3');
  ok('V61-28 6자리가 차기 전에는 인증 버튼 잠김', a.$('#suVerify').disabled === true);
  a.type(boxes[3], '4'); a.type(boxes[4], '5'); a.type(boxes[5], '6');
  ok('V61-29 6자리가 차면 인증 버튼 열림', a.$('#suVerify').disabled === false);
  /* 문자 자동 채움: 6자리가 한 칸에 들어와도 나눠 담는다 */
  boxes.forEach((b) => { b.value = ''; });
  a.type(boxes[0], '987654');
  ok('V61-30 자동 채움은 6칸에 나눠진다', boxes.map((b) => b.value).join('') === '987654');
  a.click(a.$('#suVerify'));
  await sleep(80);
  const ver = A.state.calls.filter((c) => /\/auth\/v1\/verify$/.test(c.url))[0];
  ok('V61-31 인증 요청(sms·번호·6자리)', !!ver && ver.body.type === 'sms' && ver.body.phone === '+821092188577' && ver.body.token === '987654');
  ok('V61-32 처음이면 3단계(이름+동의)로', a.$('#signupFlow [data-su-step="3"]').hidden === false);
  ok('V61-33 세션을 이 기기에 저장', !!A.window.localStorage.getItem('ttokttok_auth_session_v1') &&
    /access_token/.test(A.window.localStorage.getItem('ttokttok_auth_session_v1')));

  /* ── 5) 3단계: 이름 + 전체 동의 ───────────────────────────── */
  ok('V61-40 동의 전문은 접힌 채로 시작', a.$('#suConsentBody').hidden === true &&
    a.$('#suConsentToggle').getAttribute('aria-expanded') === 'false');
  a.click(a.$('#suConsentToggle'));
  ok('V61-41 펼치면 약관·개인정보 전문', a.$('#suConsentBody').hidden === false && /이용약관/.test(a.text('#suConsentBody')) && /개인정보/.test(a.text('#suConsentBody')));
  ok('V61-42 광고성 정보는 기본 꺼짐', a.$('#suOpt').getAttribute('aria-pressed') === 'false' && !/on/.test(a.$('#suOptChk').className));
  ok('V61-43 큰 버튼 하나 + 범위 설명', /전체 동의하고 시작/.test(a.text('#suStart')) && /필수 2개/.test(a.text('#signupFlow [data-su-step="3"]')));
  a.click(a.$('#suStart'));
  await sleep(30);
  ok('V61-44 이름 없이 누르면 저장하지 않는다', !!A.state.calls.filter((c) => /rest\/v1\/users/.test(c.url) && c.method === 'POST').length === false &&
    /이름을 넣어/.test(a.text('#suNameErr')));

  a.type(a.$('#suName'), '김순자');
  a.click(a.$('#suStart'));
  await sleep(120);
  const ins = A.state.userInsert || {};
  ok('V61-45 users 행은 본인 auth_uid·보호자 역할', ins.auth_uid === UID && ins.role === 'customer' && ins.name === '김순자');
  ok('V61-46 가입 완료 시각·약관 동의 시각을 남긴다', !!ins.signup_completed_at && !!ins.terms_agreed_at && !!ins.privacy_agreed_at);
  ok('V61-47 광고 미동의는 false·시각 없음', ins.marketing_agreed === false && (ins.marketing_agreed_at === null || ins.marketing_agreed_at === undefined));
  const cons = A.state.consentInsert || [];
  ok('V61-48 동의 기록은 필수 2행', Array.isArray(cons) && cons.length === 2, JSON.stringify(cons && cons.length));
  ok('V61-49 필수 문서 코드·버전·방식', Array.isArray(cons) &&
    cons.map((c) => c.doc_code).sort().join(',') === 'privacy-collect,terms-guardian' &&
    cons.every((c) => c.required === true && c.agreed === true && c.method === 'all_button' && c.screen === 'signup_step3' && c.doc_version === 'v1'));
  ok('V61-50 동의 행은 본인 id로 묶인다', Array.isArray(cons) && cons.every((c) => !!c.user_id && !!c.session_id));
  ok('V61-51 인증번호는 저장하지 않는다(해시·원문 없음)', !JSON.stringify(cons || {}).includes('987654') && !JSON.stringify(ins).includes('987654'));
  ok('V61-52 가입 완료 → 게이트 닫힘·보호자 홈', !a.$('#gateSheet').classList.contains('is-open') &&
    A.window.__ttokttokRole.role === 'customer' && a.$('#screen-home').classList.contains('is-active'));
  ok('V61-53 가입 역할·전화 저장', (function () {
    const sg = JSON.parse(A.window.localStorage.getItem('ttokttok_signup_v1') || '{}');
    return sg.role === 'customer' && String(sg.phone).replace(/[^0-9]/g, '') === '01092188577';
  })());

  /* ── 6) 새로고침·재방문 로그인 유지 ──────────────────────── */
  const saved = A.window.localStorage.getItem('ttokttok_auth_session_v1');
  const sgSaved = A.window.localStorage.getItem('ttokttok_signup_v1');
  let B = makeDom({ ttokttok_auth_session_v1: saved, ttokttok_signup_v1: sgSaved });
  await boot(B.window);
  await sleep(60);
  const b = helpers(B.window, B.doc);
  ok('V61-60 새로고침해도 게이트를 건너뛴다', !b.$('#entryGate').classList.contains('is-open') && b.$('#screen-home').classList.contains('is-active'));
  ok('V61-61 복원 훅에 uid·번호', !!B.window.__ttokttokAuth61 && B.window.__ttokttokAuth61.restored === true &&
    String(B.window.__ttokttokAuth61.phone).indexOf('9218') !== -1);
  ok('V61-62 만료 안 된 세션은 갱신 호출 없음', B.state.calls.filter((c) => /grant_type=refresh_token/.test(c.url)).length === 0);

  /* 만료된 세션은 조용히 갱신한다 */
  const expired = JSON.parse(saved);
  expired.expires_at = Math.floor(Date.now() / 1000) - 10;
  let C = makeDom({ ttokttok_auth_session_v1: JSON.stringify(expired), ttokttok_signup_v1: sgSaved });
  await boot(C.window);
  await sleep(120);
  const c = helpers(C.window, C.doc);
  ok('V61-63 만료 세션은 refresh_token으로 갱신', C.state.calls.filter((x) => /grant_type=refresh_token/.test(x.url)).length === 1);
  ok('V61-64 갱신 뒤에도 로그인 유지', !c.$('#entryGate').classList.contains('is-open') && !!C.window.__ttokttokAuth61);

  /* 세션 없이 재방문하면 게이트가 다시 뜬다 */
  let D = makeDom({ ttokttok_signup_v1: sgSaved });
  await boot(D.window);
  await sleep(40);
  ok('V61-65 세션이 없으면 다시 로그인', helpers(D.window, D.doc).$('#entryGate').classList.contains('is-open'));

  /* ── 7) 기존 회원은 이름·동의 없이 바로 ──────────────────── */
  let E = makeDom({}, { existingUser: true });
  await boot(E.window);
  const e = helpers(E.window, E.doc);
  e.click(e.$('#gateCta'));
  await sleep(60);
  e.type(e.$('#suPhone'), '01012345678');
  e.click(e.$('#suSend'));
  await sleep(50);
  const eb = e.$$('#suCodeBox input');
  e.type(eb[0], '246810');
  e.click(e.$('#suVerify'));
  await sleep(100);
  ok('V61-70 기존 회원은 3단계를 건너뛴다', !e.$('#gateSheet').classList.contains('is-open') &&
    E.window.__ttokttokRole.role === 'customer');
  ok('V61-71 기존 회원은 users를 다시 만들지 않는다', E.state.calls.filter((x) => /rest\/v1\/users/.test(x.url) && x.method === 'POST').length === 0);

  /* ── 8) 실패 안내 ─────────────────────────────────────────── */
  let F = makeDom({}, { otpShouldFail: true });
  await boot(F.window);
  const f = helpers(F.window, F.doc);
  f.click(f.$('#gateCta'));
  await sleep(50);
  f.type(f.$('#suPhone'), '01092188577');
  f.click(f.$('#suSend'));
  await sleep(80);
  ok('V61-80 문자 발송 실패는 사람 말로 안내', /문자를 보내지 못했어요|전화로 도와드릴까요/.test(f.text('#suPhoneErr')));
  ok('V61-81 발송 실패 시 2단계로 넘어가지 않는다', f.$('#signupFlow [data-su-step="1"]').hidden === false);

  let G = makeDom({}, { verifyShouldFail: true });
  await boot(G.window);
  const g = helpers(G.window, G.doc);
  g.click(g.$('#gateCta'));
  await sleep(50);
  g.type(g.$('#suPhone'), '01092188577');
  g.click(g.$('#suSend'));
  await sleep(50);
  g.type(g.$$('#suCodeBox input')[0], '000000');
  g.click(g.$('#suVerify'));
  await sleep(80);
  ok('V61-82 틀린 인증번호 안내', /맞지 않아요|만료|다시/.test(g.text('#suCodeErr')));
  ok('V61-83 실패해도 세션을 만들지 않는다', !G.window.localStorage.getItem('ttokttok_auth_session_v1'));

  /* ── 9) 시연 모드 플래그 ─────────────────────────────────── */
  let H = makeDom({}, { search: '?auth=demo' });
  await boot(H.window);
  const h = helpers(H.window, H.doc);
  h.click(h.$('#gateCta'));
  await sleep(60);
  ok('V61-90 ?auth=demo 는 기존 역할 카드 경로', h.$('#gateRoles').hidden === false && h.$('#signupFlow').hidden === true);
  ok('V61-91 시연 모드에서는 fetch 를 부르지 않는다', H.state.calls.filter((x) => /auth\/v1/.test(x.url)).length === 0);

  /* ── 10) 접근성·크기 ─────────────────────────────────────── */
  const css = (HTML.match(/<style>[\s\S]*?<\/style>/g) || []).join('');
  ok('V61-95 본문 17px 이상(가입 화면)', /\.su-desc\{font-size:var\(--fs-17\)/.test(css));
  ok('V61-96 버튼 56px 이상(v77: 죽은 .gate-cta2 대신 지금 첫 화면 주 버튼 .gate68 .gate-cta)',/\.su-cta\{[^}]*min-height:58px/.test(css) && /\.gate68 \.gate-cta\{[^}]*min-height:58px/.test(css));
  ok('V61-97 터치 44px 이상(링크·선택)', /\.su-link\{[^}]*min-height:44px/.test(css) && /\.su-opt\{[^}]*min-height:44px/.test(css));
  ok('V61-98 320px에서도 6칸이 들어간다', /@media\(max-width:340px\)[\s\S]{0,200}\.su-code\{gap:5px\}/.test(css));

  A.dom.window.close(); B.dom.window.close(); C.dom.window.close();
  D.dom.window.close(); E.dom.window.close(); F.dom.window.close(); G.dom.window.close(); H.dom.window.close();

  console.log('\n=== v61 jsdom: ' + pass + ' 통과 / ' + fail + ' 실패 ===');
  if (fail) { console.log(fails.map((x) => '  ✗ ' + x).join('\n')); process.exit(1); }
}
run().catch((e) => { console.error('FATAL', e); process.exit(1); });

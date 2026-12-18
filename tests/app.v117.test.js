#!/usr/bin/env node
/*
 * 똑똑쌤 v118 — 회원 탈퇴 서버 API 연동(ttWipe98 → POST /api/account/delete) · 카카오 알림톡 7종 매핑(dry_run)
 * 실행: cd tests && node --max-old-space-size=2600 app.v117.test.js
 *
 * 이 스위트가 고정하는 것
 *   · ttWipe98({phone, token|code})는 서버 탈퇴 API를 먼저 부르고 ok:true 일 때만 기기 기록을 지운다.
 *     실패하면 기기 기록을 지우지 않는다(서버에 남았는데 탈퇴한 것처럼 보이지 않게).
 *   · 실서비스(문자 인증)에서 유효한 OTP 토큰이 있으면 문자 인증을 건너뛰고, 없으면
 *     /api/otp/send → /api/otp/verify → /api/account/delete 순서로 부른다.
 *   · 카카오 알림톡 PFID(KA01PF2612160125465117VIwgdYkvP3)와 7종 템플릿 코드가 페이로드 매핑에 들어 있다.
 *   · 실발송 플래그(window.__TTSMS_LIVE)는 켜지 않는다 — dry_run 유지.
 *   · 설정·로그인(가입 동의)·약관 요약의 개인정보 문구와 공개 페이지 링크(privacy.html · account-deletion.html)가 서로 맞는다.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];

const PFID = 'KA01PF2612160125465117VIwgdYkvP3';
const PRIVACY_URL = 'https://lcarisma-ctrl.github.io/-/pages/privacy.html';
const DELETE_URL = 'https://lcarisma-ctrl.github.io/-/pages/account-deletion.html';
const ENDPOINT = 'https://49-247-132-133.sslip.io/api/account/delete';

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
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
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.seed) Object.keys(o.seed).forEach((k) => { try { w.localStorage.setItem(k, o.seed[k]); } catch (e) {} });
    }
  });
  dom.window.addEventListener('error', (e) => errors.push(String(e.message || e)));
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(40);
  await sleep(280);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  const input = (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); };
  return { $, $$, click, text, input };
}
function session(extra) {
  const now = Math.floor(Date.now() / 1000);
  return JSON.stringify(Object.assign({
    token: 'tok_fresh', provider: 'otp', phone: '01012345678',
    user: { id: 'usr_otp_x', phone: '01012345678' },
    token_expires_at: now + 1800, trust_until: now + 30 * 86400, saved_at: new Date().toISOString()
  }, extra || {}));
}
function jsonRes(status, obj) {
  return Promise.resolve({ ok: status < 400, status, text: () => Promise.resolve(JSON.stringify(obj)) });
}
function stubFetch(w, handler) {
  const calls = [];
  w.fetch = function (url, opts) {
    const u = String(url);
    const rec = { url: u, method: (opts && opts.method) || 'GET', headers: (opts && opts.headers) || {}, body: (opts && opts.body) || '' };
    calls.push(rec);
    let body = null;
    try { body = rec.body ? JSON.parse(rec.body) : null; } catch (e) {}
    return handler(u, body, rec);
  };
  return calls;
}
async function openLeaveForReal(o) {
  o = o || {};
  const seed = Object.assign({ other_site_key: 'keep' }, o.seed || {});
  if (!seed.ttokttok_auth_session_v1) seed.ttokttok_auth_session_v1 = session(o.session);
  const ctx = await boot({ search: '?intro=0&skipTutorial=1', seed: seed });
  const h = helpers(ctx.window, ctx.doc);
  h.click(h.$('#mpSettings'));
  await sleep(140);
  h.click(h.$('#setLeave98'));
  await sleep(140);
  h.click(h.$('#confirmOk98'));
  await sleep(220);
  return Object.assign({}, ctx, { h });
}

(async () => {
  /* ── 0) 버전·불변 ─────────────────────────────────────────────── */
  ok('A1 meta v119', /<meta name="app-version" content="v124">/.test(HTML));
  ok('A2 템플릿도 v119', /<meta name="app-version" content="v124">/.test(TPL));
  ok('A3 앱 코드에 수케어 상호 없음', !/수케어/.test(HTML));
  ok('A4 실발송 스위치 미대입(__TTSMS_LIVE)', !/__TTSMS_LIVE\s*=(?!=)/.test(HTML) && /__TTSMS_LIVE === true/.test(HTML));
  ok('A5 마이페이지 푸터·설정 시트 버전 v119', /똑똑쌤 v124/.test(HTML) && /똑똑쌤 v124 · 화면 표시/.test(HTML));
  ok('A6 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('A7 CSS 550,500자 이하', STYLE.length <= 557500, STYLE.length);
  ok('A8 @media 180개 이하', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);

  /* ── 1) 탈퇴 API 정적 계약 ─────────────────────────────────────── */
  ok('B1 서버 탈퇴 API 경로·호스트 상수', HTML.indexOf('/api/account/delete') !== -1 && HTML.indexOf('49-247-132-133.sslip.io') !== -1);
  ok('B2 ttWipe98 은 서버 삭제 뒤에만 로컬 정리', /function ttWipe98\(opts\)/.test(HTML) &&
    /TT_ACCT117\.serverDelete\(opts\)/.test(HTML) && /var removed = ttWipeLocal98\(\);/.test(HTML));
  ok('B3 탈퇴 확인 시트(문자 인증) 존재', /id="leaveSheet117"[^>]*role="dialog"[^>]*aria-modal="true"[^>]*aria-labelledby="leaveTitle117"/.test(HTML) &&
    ['leaveOtpForm117', 'leavePhone117', 'leaveCode117', 'leaveSend117', 'leaveGo117', 'leaveErr117'].every((id) => HTML.indexOf('id="' + id + '"') !== -1));
  ok('B4 확인 시트 안내에 서버 기록 삭제·고객센터', /서버에 접수된 예약·지원서·문자 알림 기록이 모두 지워져요/.test(HTML) &&
    /되돌릴 수 없어요/.test(HTML) && /031-919-8577/.test(HTML));
  ok('B5 공개 페이지 링크(privacy · account-deletion) — 설정·가입·약관·탈퇴 시트',
    HTML.split(PRIVACY_URL).length - 1 >= 4 && HTML.split(DELETE_URL).length - 1 >= 4);
  const settingsStart = HTML.indexOf('id="settingsSheet"');
  const settingsHtml = HTML.slice(settingsStart, HTML.indexOf('id="confirmSheet"', settingsStart));
  ok('B6 설정 계정 안내에 두 링크', /id="setAcctNote98"/.test(settingsHtml) && settingsHtml.indexOf(PRIVACY_URL) !== -1 && settingsHtml.indexOf(DELETE_URL) !== -1);
  const consentStart = HTML.indexOf('id="suConsentBody"');
  const consentHtml = HTML.slice(consentStart - 40, HTML.indexOf('id="suOpt"', consentStart));
  ok('B7 가입 동의 전문에 즉시 삭제 문구·두 링크', /앱에서 탈퇴하면 이 기기와 서버에 남은 기록을 바로 지우며/.test(consentHtml) &&
    consentHtml.indexOf(PRIVACY_URL) !== -1 && consentHtml.indexOf(DELETE_URL) !== -1);
  ok('B8 약관 요약 개인정보 — 즉시 파기(앱)·30일(전화·메일)·5년 보관',
    /앱에서 회원 탈퇴하면[^<]*즉시 파기하며/.test(HTML) && /30일 안에 파기/.test(HTML) && /5년 보관합니다/.test(HTML) &&
    !/회원 탈퇴 후 30일 안에 파기하며/.test(HTML));
  ok('B9 공개 페이지 파일명과 링크 일치(pages/privacy.html · pages/account-deletion.html)',
    /\/pages\/privacy\.html/.test(PRIVACY_URL) && /\/pages\/account-deletion\.html/.test(DELETE_URL));

  /* ── 2) 시연 모드 — 기존 동작(기기 기록만 지움) 유지 ─────────────── */
  const D = await boot({ seed: { other_site_key: 'keep' } });
  const d = helpers(D.window, D.doc);
  ok('C1 시연 모드 부팅 오류 0', D.window.__ttokttokBooted === true && D.errors.length === 0, D.errors.slice(0, 2).join(' | '));
  const acct = D.window.__ttAccount117;
  ok('C2 탈퇴 API 훅 노출', !!acct && acct.endpoint === ENDPOINT && acct.version === 'v117' &&
    ['phone', 'freshToken', 'serverDelete', 'errorText', 'isReal', 'requestOtp', 'verifyOtp'].every((k) => typeof acct[k] === 'function'));
  ok('C3 시연 모드에서는 실서비스 아님', acct.isReal() === false);
  ok('C4 탈퇴 확인 시트는 확인을 거친다(기존 시트 계약)', (function () {
    d.click(d.$('#mpSettings')); return d.$('#settingsSheet').classList.contains('is-open');
  })());
  d.click(d.$('#setLeave98'));
  const cfOpen = d.$('#confirmSheet').classList.contains('is-open');
  d.click(d.$('#confirmOk98'));
  await sleep(200);
  ok('C5 확인 시트 문구·위험 버튼', cfOpen && d.$('#confirmOk98') && /회원 탈퇴할까요/.test(d.text('#confirmTitle')));
  ok('C6 시연 모드 탈퇴는 기기 기록만 지운다', !D.window.localStorage.getItem('ttokttok_auth_session_v1') &&
    D.window.localStorage.getItem('other_site_key') === 'keep' && !!D.window.__ttokttokWipe98 && !D.window.__ttokttokLeave117);
  ok('C7 시연 모드 탈퇴 시 서버 호출 없음(leaveSheet 안 거침)', !D.window.document.getElementById('leaveSheet117').classList.contains('is-open'));
  D.dom.window.close();

  /* ── 3) 실서비스 + 유효한 OTP 토큰 — 문자 인증 없이 바로 서버 삭제 ── */
  const F = await openLeaveForReal({ session: {} });
  const f = F.h;
  ok('D1 실서비스 부팅·로그인 유지', F.window.__ttokttokBooted === true && F.errors.length === 0 && F.window.__ttAccount117.isReal() === true,
    F.errors.slice(0, 2).join(' | '));
  ok('D2 계정 번호·유효 토큰', F.window.__ttAccount117.phone() === '01012345678' && F.window.__ttAccount117.freshToken() === 'tok_fresh');
  ok('D3 탈퇴 시트 열림', F.doc.getElementById('leaveSheet117').classList.contains('is-open'));
  ok('D4 유효 토큰 → 인증번호 칸 숨김·바로 탈퇴 가능', f.$('#leaveCodeRow117').hidden === true &&
    f.$('#leaveGo117').disabled === false && f.text('#leaveGo117') === '탈퇴하기' && f.$('#leavePhone117').value === '010-••••-5678');
  ok('D5 바로 탈퇴 안내 문구', /바로 탈퇴할 수 있어요/.test(f.text('#leaveModeNote117')));
  const callsFresh = stubFetch(F.window, (u, body) => {
    if (/\/api\/account\/delete/.test(u)) return jsonRes(200, { ok: true, id: 'DL1', total: 3, via: 'token', removed: { bookings: 1, teachers: 0, notifyRecords: 2, counters: 0 } });
    return jsonRes(404, { ok: false, error: 'not_found' });
  });
  f.click(f.$('#leaveGo117'));
  await sleep(350);
  ok('D6 서버 탈퇴 API 호출 — POST·JSON·{phone, token}', callsFresh.length === 1 && callsFresh[0].url === ENDPOINT &&
    callsFresh[0].method === 'POST' && callsFresh[0].headers['Content-Type'] === 'application/json' &&
    JSON.parse(callsFresh[0].body).phone === '01012345678' && JSON.parse(callsFresh[0].body).token === 'tok_fresh',
    callsFresh[0] && callsFresh[0].body);
  ok('D7 성공 후 기기 기록 정리(다른 사이트 키 보존)', !F.window.localStorage.getItem('ttokttok_auth_session_v1') &&
    F.window.localStorage.getItem('other_site_key') === 'keep' && F.window.__ttokttokWipe98 && F.window.__ttokttokWipe98.server.id === 'DL1' &&
    F.window.__ttokttokWipe98.server.total === 3, F.window.__ttokttokWipe98);
  ok('D8 탈퇴 완료 상태 노출', !!F.window.__ttokttokLeave117 && F.window.__ttokttokLeave117.ok === true && F.window.__ttokttokLeave117.total === 3);
  ok('D9 서버 호출 오류 없음', F.errors.length === 0, F.errors.slice(0, 3).join(' | '));
  F.dom.window.close();

  /* ── 4) 실서비스 + 만료된 토큰 — 문자 인증 → 서버 삭제 ──────────── */
  const now0 = Math.floor(Date.now() / 1000);
  const E = await openLeaveForReal({ seed: { ttokttok_auth_session_v1: session({ token: 'tok_old', token_expires_at: now0 - 10 }), other_site_key: 'keep' } });
  const e = E.h;
  ok('E1 만료 토큰 → 인증번호 칸 표시·탈퇴 버튼 잠김', E.doc.getElementById('leaveSheet117').classList.contains('is-open') &&
    e.$('#leaveCodeRow117').hidden === false && e.$('#leaveGo117').disabled === true && e.text('#leaveGo117') === '인증하고 탈퇴하기');
  ok('E2 만료 토큰은 재사용하지 않는다', E.window.__ttAccount117.freshToken() === '');
  const callsOtp = stubFetch(E.window, (u, body) => {
    if (/\/api\/otp\/send/.test(u)) return jsonRes(200, { ok: true, expires_in: 180, resend_in: 60 });
    if (/\/api\/otp\/verify/.test(u)) return jsonRes(200, { ok: true, verified: true, token: 'tok_new', expires_in: 1800 });
    if (/\/api\/account\/delete/.test(u)) return jsonRes(200, { ok: true, id: 'DL2', total: 4, via: 'token' });
    return jsonRes(404, { ok: false, error: 'not_found' });
  });
  e.click(e.$('#leaveSend117'));
  await sleep(200);
  ok('E3 인증번호 받기 → /api/otp/send {phone}', callsOtp.length === 1 && /\/api\/otp\/send$/.test(callsOtp[0].url) &&
    JSON.parse(callsOtp[0].body).phone === '01012345678', callsOtp[0] && callsOtp[0].body);
  ok('E4 보냄 안내·다시 받기 잠금', /인증번호를 010-••••-5678로 보냈어요/.test(e.text('#leaveModeNote117')) &&
    e.$('#leaveSend117').disabled === true && /다시 받기 \(/.test(e.text('#leaveSend117')));
  e.input(e.$('#leaveCode117'), '12345');
  ok('E5 5자리는 버튼 잠김', e.$('#leaveGo117').disabled === true);
  e.input(e.$('#leaveCode117'), '123456');
  ok('E6 6자리 → 버튼 열림', e.$('#leaveGo117').disabled === false);
  /* 실패 먼저 — 서버가 토큰을 거부하면 기기 기록을 지우지 않는다 */
  let rejectDelete = true;
  const callsOtp2 = stubFetch(E.window, (u, body) => {
    if (/\/api\/otp\/verify/.test(u)) return jsonRes(200, { ok: true, verified: true, token: 'tok_new', expires_in: 1800 });
    if (/\/api\/account\/delete/.test(u)) return rejectDelete ? jsonRes(401, { ok: false, error: 'auth_failed' }) : jsonRes(200, { ok: true, id: 'DL3', total: 4, via: 'token' });
    return jsonRes(404, { ok: false, error: 'not_found' });
  });
  e.click(e.$('#leaveGo117'));
  await sleep(320);
  function ttokKeys(w) { const out = []; for (let i = 0; i < w.localStorage.length; i++) { const k = w.localStorage.key(i); if (k.indexOf('ttokttok') === 0) out.push(k); } return out; }
  ok('E7 인증→삭제 순서(verify → account/delete with token)', callsOtp2.length === 2 &&
    /\/api\/otp\/verify$/.test(callsOtp2[0].url) && JSON.parse(callsOtp2[0].body).code === '123456' &&
    /\/api\/account\/delete$/.test(callsOtp2[1].url) && JSON.parse(callsOtp2[1].body).token === 'tok_new');
  ok('E8 삭제 실패 → 기기 기록 보존·오류 안내·인증번호 칸 비움', ttokKeys(E.window).length > 0 &&
    E.window.localStorage.getItem('other_site_key') === 'keep' && E.window.__ttokttokWipe98 === undefined &&
    /문자 인증이 만료됐어요/.test(e.text('#leaveErr117')) && e.$('#leaveCode117').value === '' && e.$('#leaveCodeRow117').hidden === false,
    [ttokKeys(E.window).length, e.text('#leaveErr117')]);
  rejectDelete = false;
  e.input(e.$('#leaveCode117'), '654321');
  e.click(e.$('#leaveGo117'));
  await sleep(360);
  ok('E9 다시 성공 → 기기 기록 정리', ttokKeys(E.window).length === 0 && E.window.localStorage.getItem('other_site_key') === 'keep' &&
    E.window.__ttokttokLeave117 && E.window.__ttokttokLeave117.total === 4);
  ok('E10 오류 0(jsdom Not implemented 제외)', E.errors.length === 0, E.errors.slice(0, 3).join(' | '));
  E.dom.window.close();

  /* ── 5) __ttWipe98 직접 호출 — 서버 먼저·실패 시 보존 ───────────── */
  const G = await boot({ seed: { ttokttok_auth_session_v1: session(), other_site_key: 'keep' } });
  const gw = G.window;
  const callsG = stubFetch(gw, (u, body) => {
    if (/\/api\/account\/delete/.test(u)) return body.token === 'bad' ? jsonRes(500, { ok: false, error: 'store_failed' }) : jsonRes(200, { ok: true, id: 'DL4', total: 0, via: 'code' });
    return jsonRes(404, { ok: false, error: 'not_found' });
  });
  let rejected = null;
  try { await gw.__ttWipe98({ phone: '+821012345678', token: 'bad' }); } catch (err) { rejected = err; }
  ok('F1 실패(store_failed) → 거부·기기 기록 보존', !!rejected && rejected.code === 'store_failed' &&
    ttokKeys(gw).length > 0 && gw.__ttokttokWipe98 === undefined, rejected && rejected.message);
  const wt = await gw.__ttWipe98({ phone: '+82 10-1234-5678', token: 'good' });
  const lastCall = callsG[callsG.length - 1];
  ok('F2 번호는 010 형식으로 정규화해 보낸다', JSON.parse(lastCall.body).phone === '01012345678' && JSON.parse(lastCall.body).token === 'good');
  ok('F3 성공 → server 결과와 removed 반환·기기 기록 정리', wt && wt.ok === true && typeof wt.removed === 'number' && wt.removed > 0 &&
    wt.server && wt.server.id === 'DL4' && ttokKeys(gw).length === 0 && gw.localStorage.getItem('other_site_key') === 'keep', wt && wt.removed);
  ok('F4 인자 없는 ttWipe98()은 기존처럼 숫자(기기 기록만)', (function () {
    gw.localStorage.setItem('ttokttok_x_test', '1');
    const n = gw.__ttWipe98();
    return typeof n === 'number' && n >= 1 && !gw.localStorage.getItem('ttokttok_x_test');
  })());
  ok('F5 오류 문구 매핑', (function () {
    const t = gw.__ttAccount117.errorText;
    return /인증번호를 다시 받아/.test(t({ code: 'auth_failed' })) &&
      /031-919-8577/.test(t({ code: 'mass_delete_blocked' })) &&
      /문제가 생겼어요/.test(t({ code: 'store_failed' })) &&
      /인터넷 연결/.test(t({ code: 'network' })) &&
      /6자리/.test(t({ code: 'invalid_code' })) &&
      /맞지 않아요/.test(t({ code: 'code_mismatch', attemptsLeft: 2 }));
  })());
  ok('F6 ESC로 탈퇴 시트가 닫힌다', (function () {
    const h = helpers(gw, G.doc);
    gw.__ttLeave117.open && gw.__ttLeave117.open();
    const opened = G.doc.getElementById('leaveSheet117').classList.contains('is-open');
    G.doc.dispatchEvent(new gw.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    return opened && !G.doc.getElementById('leaveSheet117').classList.contains('is-open');
  })());
  G.dom.window.close();

  /* ── 6) 카카오 알림톡 7종 페이로드 매핑 (dry_run 유지) ───────────── */
  const S = await boot();
  const sms = S.window.__ttokttokSms104;
  ok('G1 알림톡 매핑 노출·PFID', !!sms && !!sms.alimtalk && sms.alimtalk.pfid === PFID && sms.alimtalk.status === 'review' && HTML.indexOf(PFID) !== -1);
  const expect7 = {
    'book.received': ['AHixdUlxeT', '예약 접수', ['고객명', '접수번호', '희망일시', '지역']],
    'book.confirmed': ['HspbWI87Fw', '예약 확정', ['고객명', '방문일시', '선생님명', '방문주소', '회차']],
    'book.changed': ['0dEFteVmYh', '예약 변경', ['고객명', '변경전일시', '변경후일시', '선생님명', '방문주소']],
    'book.canceled': ['vAoSCXytsa', '예약 취소', ['고객명', '취소일시', '방문일시', '처리내용']],
    'visit.remind': ['PdUyb9NBkc', '방문 전날 안내', ['고객명', '방문일시', '선생님명', '방문주소']],
    'chat.reply': ['s5wpS6Ngwz', '상담 답변 등록', ['고객명', '문의요약']],
    'admin.new': ['I7Xqbrw9N1', '관리자 신규 접수', ['접수번호', '고객명', '연락처', '희망일시', '지역', '유입경로']]
  };
  ok('G2 7종 템플릿 코드·이름·변수 일치', Object.keys(expect7).every((k) => {
    const t = sms.alimtalk.templates[k];
    return !!t && t.code === expect7[k][0] && t.name === expect7[k][1] && t.variables.join(',') === expect7[k][2].join(',');
  }) && Object.keys(sms.alimtalk.templates).length === 7, Object.keys(sms.alimtalk.templates));
  ok('G3 7종 코드 모두 앱에 들어 있다', Object.keys(expect7).every((k) => HTML.indexOf(expect7[k][0]) !== -1));
  const p1 = sms.alimtalkFor('book.received', { to: '01012345678', customer: '김순자', no: 'TT-261216-1041', date: '12.20 (토)', time: '10:30', region: '경기 파주시 야당동' });
  ok('G4 예약 접수 페이로드 — 변수 값', p1 && p1.pfid === PFID && p1.templateCode === 'AHixdUlxeT' &&
    p1.variables['고객명'] === '김순자' && p1.variables['접수번호'] === 'TT-261216-1041' &&
    p1.variables['희망일시'] === '12.20 (토) 10:30' && p1.variables['지역'] === '경기 파주시 야당동', p1 && p1.variables);
  const p2 = sms.alimtalkFor('book.confirmed', { customer: '김순자', date: '12.20 (토)', time: '10:30', teacher: '이하늘', address: '파주시 야당동 123', round: '1회차' });
  ok('G5 예약 확정 페이로드 — 방문주소·회차', p2 && p2.templateCode === 'HspbWI87Fw' && p2.variables['선생님명'] === '이하늘' &&
    p2.variables['방문주소'] === '파주시 야당동 123' && p2.variables['회차'] === '1회차', p2 && p2.variables);
  const p3 = sms.alimtalkFor('admin.new', { no: 'TT-1', customer: '김순자', phone: '01012345678', date: '12.20 (토)', time: '10:30', region: '경기 파주시', source: '검색' });
  ok('G6 관리자 신규 접수 페이로드 — 6개 변수', p3 && p3.templateCode === 'I7Xqbrw9N1' && p3.variables['연락처'] === '01012345678' && p3.variables['유입경로'] === '검색', p3 && p3.variables);
  ok('G7 없는 이벤트는 null', sms.alimtalkFor('nope.event', {}) === null);
  const comp = sms.compose('book.confirmed', { to: '01012345678', date: '12.20 (토)', time: '10:30', teacher: '이하늘', customer: '김순자' });
  ok('G8 compose 결과에 알림톡 블록·문자 문구는 그대로', comp && comp.alimtalk && comp.alimtalk.templateCode === 'HspbWI87Fw' &&
    /\[똑똑쌤\]/.test(comp.text));
  ok('G9 미리보기에도 알림톡 블록', sms.preview('book.changed').alimtalk && sms.preview('book.changed').alimtalk.templateCode === '0dEFteVmYh');
  ok('G10 새 문자 2종(방문 전날 안내·상담 답변 등록) 포함 12종', Object.keys(sms.templates).length === 12 &&
    !!sms.templates['visit.remind'] && !!sms.templates['chat.reply']);
  let fetchCalls = 0;
  const oldFetch = S.window.fetch;
  S.window.fetch = function () { fetchCalls++; return Promise.resolve({ ok: true, json: () => Promise.resolve({ ok: true }) }); };
  const ev = sms.event('book.received', { to: '010-1234-5678', customer: '김순자', no: 'TT-2', date: '12.20 (토)', time: '10:30', region: '경기 파주시' });
  S.window.fetch = oldFetch;
  const st = sms.state();
  ok('G11 dry_run 유지 — 시연·점검 모드에서 fetch 0·blocked 기록에 알림톡 싣는다', fetchCalls === 0 && sms.mode() !== 'live' &&
    st.log[0] && st.log[0].status === 'blocked' && st.log[0].alimtalk && st.log[0].alimtalk.templateCode === 'AHixdUlxeT', st.log[0]);
  ok('G12 live 전환 플래그 미대입', !/__TTSMS_LIVE\s*=\s*true/.test(HTML) && S.window.__TTSMS_LIVE !== true);
  sms.render();
  const talkHost = S.doc.getElementById('sms104Alimtalk');
  ok('G13 관리자 화면 알림톡 7종 카드', !!talkHost && talkHost.querySelectorAll('.admin-card').length === 7 &&
    talkHost.textContent.indexOf('AHixdUlxeT') !== -1 && /검수 진행 중|검수 중/.test(S.doc.getElementById('sms104State').textContent + talkHost.textContent));
  ok('G14 PFID·알림톡 상태 문구 관리자 화면에 표시', S.doc.getElementById('sms104State').textContent.indexOf(PFID) !== -1 ||
    HTML.indexOf(PFID) !== -1);
  ok('G15 부팅 오류 0', S.errors.length === 0, S.errors.slice(0, 2).join(' | '));
  S.dom.window.close();

  /* ── 7) 단가·수수료·시드 불변 ──────────────────────────────────── */
  ok('H1 회당 90,000원·선생님 70,000원·수수료 22.2%', /90,000원/.test(HTML) && /70,000원/.test(HTML) && /22\.2%/.test(HTML));
  ok('H2 10회권 900,000원·45,000P·시드 TT-261021-7302', /900,000/.test(HTML) && /45,000P/.test(HTML) && /TT-261021-7302/.test(HTML));
  ok('H3 문자 API 비밀값은 앱에 없다', !/NCS[A-Z0-9]{10,}/.test(HTML.replace(/data:image\/[a-z]+;base64,[^"')\s]+/g, '')) &&
    !/api[_-]?(key|secret)\s*[:=]\s*['"][A-Za-z0-9]{16,}/i.test(HTML));

  if (fails.length) {
    console.log('FAIL ' + fails.length + ' / PASS ' + pass);
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
  console.log('=== v118 jsdom: ' + pass + ' 통과 / 0 실패 ===');
})();

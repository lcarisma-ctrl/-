/* 똑똑쌤 v98 — 카카오 로그인 · 전 역할 공통 설정(내 정보·알림·계정·로그아웃·회원 탈퇴) · 10회권 정식 등록
   실행: cd tests && node app.v98.test.js */
'use strict';
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const ROOT = path.dirname(__dirname);
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style[^>]*>([\s\S]*?)<\/style>/) || ['', ''])[1];

let pass = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) { pass++; console.log('  ✓ ' + name); }
  else { fails.push(name + (detail !== undefined ? ' :: ' + detail : '')); console.log('  ✗ ' + name + (detail !== undefined ? ' :: ' + detail : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function boot(seed, opts) {
  const o = opts || {};
  const dom = new JSDOM(HTML, {
    beforeParse(window) { window.__TT_DEVTOOLS__ = true; },
    runScripts: 'dangerously', pretendToBeVisual: true,
    url: o.url || 'http://localhost/?auth=demo&intro=0&skipTutorial=1'
  });
  if (seed) {
    Object.keys(seed).forEach((k) => { try { dom.window.localStorage.setItem(k, seed[k]); } catch (e) {} });
  }
  const errors = [];
  dom.window.addEventListener('error', (e) => errors.push(String(e.message || e)));
  await new Promise((res) => {
    const t0 = Date.now();
    (function wait() {
      if (dom.window.__ttokttokBooted || Date.now() - t0 > 9000) return res();
      setTimeout(wait, 40);
    })();
  });
  await sleep(320);
  return { window: dom.window, doc: dom.window.document, errors };
}

function H(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (!el) throw new Error('click target missing'); el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const set = (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); el.dispatchEvent(new w.Event('change', { bubbles: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, set, text };
}

(async () => {
  ok('V98-01 meta v98', /<meta name="app-version" content="v154">/.test(HTML));

  /* ── 1) 카카오 로그인 — 버튼·키·시크릿 ─────────────────────── */
  const kb = HTML.slice(HTML.indexOf('id="suKakao"') - 400, HTML.indexOf('id="suKakao"') + 700);
  ok('V98-02 로그인 시트에 카카오 버튼(휴대폰 번호 입력보다 위)', /id="suKakao"/.test(HTML) &&
    HTML.indexOf('id="suKakao"') < HTML.indexOf('id="suPhoneField"'));
  ok('V98-03 카카오 공식 색(노랑 배경·검정 심벌/글자)', /--kakao:#FEE500/.test(STYLE) &&
    /\.kk98-btn\{[^}]*background:var\(--kakao\)/.test(STYLE) && /\.kk98-btn\{[^}]*color:var\(--on-kakao\)/.test(STYLE) &&
    /\.kk98-btn .kk98-sym svg\{[^}]*display:block/.test(STYLE));
  ok('V98-04 버튼 높이 52px(카카오 가이드)', /\.kk98-btn\{[^}]*min-height:52px/.test(STYLE) &&
    /if \(c\.contains\('kk98-btn'\)\) return 52;/.test(HTML));
  ok('V98-05 카카오 심벌 SVG + 문구', /kk98-sym[\s\S]{0,300}<svg viewBox="0 0 24 24"/.test(kb) && /카카오로 시작하기/.test(kb));
  ok('V98-06 공개 JavaScript 키만 쓴다(REST/Admin 시크릿 없음)', /d1425671c21567acb70343849b59d492/.test(HTML) &&
    !/62a979f20b01df06999a3079e5a80430/.test(HTML) && !/client_secret|clientSecret|KakaoAK /.test(HTML));
  ok('V98-07 SDK는 누를 때만 불러온다(부팅 시 외부 요청 0)', /kakaoSdk98/.test(HTML) &&
    /kakao_js_sdk\/2\.7\.4\/kakao\.min\.js/.test(HTML) && !/<script[^>]+kakao_js_sdk/.test(HTML));
  ok('V98-08 인가코드로 돌아오면 서버에서 토큰 교환', /function kakaoBoot98\(/.test(HTML) &&
    /\[\?&\]code=\(\[\^&\]\+\)/.test(HTML) && /\/api\/kakao\/token/.test(HTML) &&
    /redirect_uri: redirect/.test(HTML) && !/response_type: 'token'/.test(HTML));
  ok('V98-08b 카카오 JS SDK 2.7에는 팝업 로그인이 없다 — authorize만 쓴다', /Kakao\.Auth\.authorize\(\{ redirectUri: kakaoRedirectUri98\(\)/.test(HTML) &&
    !/Kakao\.Auth\.login/.test(HTML));

  const A = await boot();
  const a = H(A.window, A.doc);
  ok('V98-09 부팅 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  ok('V98-10 카카오·설정 훅 노출', !!(A.window.__ttokttokKakao98 && A.window.__ttokttokKakao98.afterProfile) &&
    !!(A.window.__ttSettings98 && A.window.__ttSettings98.sync) && !!(A.window.__ttProfile98 && A.window.__ttProfile98.set));

  /* ── 2) 카카오로 처음 온 사람 — 역할 선택 → 휴대폰 확인 ────── */
  a.click(a.$('#gateSignupLink'));
  await sleep(120);
  ok('V98-11 카카오 버튼은 로그인 시트 안', !!a.$('#gateSheet #suKakao') && a.$('#suKakao').hasAttribute('data-kakao-login'));
  A.window.__ttokttokKakao98.afterProfile({ id: '998877', nickname: '현수' });
  await sleep(120);
  ok('V98-12 처음이면 역할 선택이 먼저 뜬다', !a.$('#kakaoRole98').hidden &&
    /카카오로 시작하기/.test(a.text('#gateSheetTitle')) && /역할/.test(a.text('#gateSheetDesc')),
    a.text('#gateSheetTitle') + ' / ' + a.text('#gateSheetDesc'));
  ok('V98-13 역할 2개(고객·선생님) + 닉네임 인사', a.$$('#kakaoRole98 [data-kakao-role]').length === 2 &&
    /고객으로 시작/.test(a.text('#kakaoRole98')) && /선생님으로 시작/.test(a.text('#kakaoRole98')) &&
    /현수/.test(a.text('#kr98Lead')));
  ok('V98-14 역할을 고르는 동안 카카오 버튼·번호 안내는 숨긴다', a.$('#suKakao').hidden &&
    /30일/.test(a.text('#kakaoRole98')));
  a.click(a.$('[data-kakao-role="therapist"]'));
  await sleep(140);
  ok('V98-15 역할 선택 → 휴대폰 본인확인 1회로 이어진다', a.$('#kakaoRole98').hidden &&
    a.$('#signupFlow').hidden === false && /본인확인/.test(a.text('#suPhoneNote')) &&
    /선생님 화면/.test(a.text('#suPhoneNote')), a.text('#suPhoneNote'));
  ok('V98-16 고른 역할이 가입 저장에 쓰인다', /var rk98 = \(KAKAO98\.pending && ROLE_DEF\[KAKAO98\.pending\.role\]\)/.test(HTML) &&
    /role: rk98,/.test(HTML) && /ttFinishLogin\(name, SU\.phone, rk98, false\)/.test(HTML));
  ok('V98-17 기기 신뢰 30일을 기록한다', /trustUntil: new Date\(Date\.now\(\) \+ 30 \* 86400000\)/.test(HTML));
  a.click(a.$('#kr98Back'));
  await sleep(100);

  /* ── 3) 설정 시트 — 전 역할 공통 ───────────────────────────── */
  const S = await boot();
  const s = H(S.window, S.doc);
  s.click(s.$('[data-login="customer"]'));
  await sleep(260);
  s.click(s.$('#mpSettings'));
  await sleep(200);
  const sheet = s.$('#settingsSheet');
  ok('V98-18 고객 톱니바퀴 → 설정 시트', sheet.classList.contains('is-open') && s.$('#screen-mypage #mpSettings'));
  ok('V98-19 설정 줄 21개(v100 모드·파트너 2줄 추가)', s.$$('#settingsSheet .set-row').length === 21,
    String(s.$$('#settingsSheet .set-row').length));
  const secs = s.$$('#settingsSheet .set-title').map((el) => el.textContent.trim());
  ok('V98-20 구역 — 내 정보·알림 설정·계정 및 로그인·화면 표시·앱 정보', ['내 정보', '알림 설정', '계정 및 로그인', '화면 표시', '앱 정보 · 고객센터'].every((t) => secs.indexOf(t) > -1), secs.join('/'));
  ok('V98-21 내 정보 — 이름·휴대폰(가림)·기본 방문 주소 + 수정 버튼', !!s.$('#setName') && /^010-••••-\d{4}$/.test(s.text('#setPhone')) &&
    !!s.$('#setAddr') && !!s.$('#setEditToggle') && !!s.$('#setEditForm'));
  ok('V98-22 알림 3종 스위치(role=switch · aria-checked)', s.$$('#settingsSheet [data-set-noti]').length === 3 &&
    s.$('#settingsSheet [data-set-noti="booking"]').getAttribute('role') === 'switch' &&
    s.$('#settingsSheet [data-set-noti="booking"]').getAttribute('aria-checked') === 'true' &&
    s.$('#settingsSheet [data-set-noti="notice"]').getAttribute('aria-checked') === 'false');
  s.click(s.$('#settingsSheet [data-set-noti="notice"]'));
  await sleep(80);
  const prefs = JSON.parse(S.window.localStorage.getItem('ttokttok_notif_prefs_v1') || '{}');
  ok('V98-23 알림 스위치를 누르면 이 기기에 저장', prefs.notice === true &&
    s.$('#settingsSheet [data-set-noti="notice"]').getAttribute('aria-checked') === 'true', JSON.stringify(prefs));
  s.click(s.$('#settingsSheet [data-set-noti="booking"]'));
  await sleep(80);
  const prefs2 = JSON.parse(S.window.localStorage.getItem('ttokttok_notif_prefs_v1') || '{}');
  ok('V98-24 스위치는 서로 따로 동작', prefs2.booking === false && prefs2.notice === true && prefs2.chat === true, JSON.stringify(prefs2));
  ok('V98-25 계정 — 휴대폰 인증 상태·카카오 연결·로그아웃·회원 탈퇴', /인증됨/.test(s.text('#setPhoneState98')) &&
    /연결 안 됨/.test(s.text('#setKakaoState98')) && !!s.$('#settingsSheet [data-logout]') &&
    !!s.$('#setLeave98') && s.$('#setLeave98').classList.contains('set-danger'));
  ok('V98-26 앱 정보 — 알림함·공지사항·고객센터·약관·버전', /알림함/.test(s.text('#settingsSheet')) &&
    /공지사항/.test(s.text('#setNotice98')) && /문의·건의/.test(s.text('#settingsSheet')) &&
    /개인정보처리방침/.test(s.text('#settingsSheet')) && /v154/.test(s.text('#setVer98')), s.text('#setVer98'));

  /* 옛 시연용 문구 정리 */
  const setTxt = s.text('#settingsSheet');
  ok('V98-27 설정 시트에서 옛 시연용 문구 제거', !/실제 인증 문자는 보내지 않아요/.test(HTML) &&
    !/이 화면은 시연용이에요/.test(setTxt) && !/비밀번호 없이 휴대폰 번호/.test(setTxt));
  ok('V98-28 기기 신뢰 30일 안내 그대로', /30일 동안 다시 로그인하지 않아요/.test(setTxt));

  /* 내 정보 수정 */
  s.click(s.$('#setEditToggle'));
  await sleep(100);
  ok('V98-29 내 정보 수정 폼이 열리고 지금 값이 채워진다', s.$('#setEditForm').hidden === false &&
    s.$('#setInputName98').value === '현수' && /^\d/.test(s.$('#setInputPhone98').value));
  s.set(s.$('#setInputName98'), '김');
  s.click(s.$('#setEditSave98'));
  await sleep(80);
  ok('V98-30 이름이 짧으면 저장하지 않고 알린다', /두 글자/.test(s.text('#setEditErr98')) && s.$('#setEditForm').hidden === false);
  s.set(s.$('#setInputName98'), '김순자');
  s.set(s.$('#setInputPhone98'), '01092188577');
  s.set(s.$('#setInputAddr98'), '파주시 와석순환로515번길 10');
  s.click(s.$('#setEditSave98'));
  await sleep(160);
  const acc = JSON.parse(S.window.localStorage.getItem('ttokttok_account_v3') || '{}');
  ok('V98-31 저장하면 계정·이 기기 번호에 함께 남는다', s.$('#setEditForm').hidden === true &&
    s.text('#setName') === '김순자' && /8577/.test(s.text('#setPhone')) &&
    s.text('#setAddr') === '파주시 와석순환로515번길 10' &&
    acc.profile && acc.profile.name === '김순자' && String(acc.profile.phone).replace(/[^0-9]/g, '') === '01092188577',
    JSON.stringify(acc.profile || {}));
  ok('V98-32 마이페이지 이름도 함께 바뀐다', s.text('#mpName') === '김순자', s.text('#mpName'));

  /* 로그아웃 — 확인 시트를 거친다 */
  s.click(s.$('#settingsSheet [data-logout]'));
  await sleep(160);
  ok('V98-33 로그아웃은 바로 되지 않고 확인을 묻는다', s.$('#confirmSheet').classList.contains('is-open') &&
    /로그아웃할까요/.test(s.text('#confirmTitle')) && !!s.$('#entryGate') &&
    !s.$('#entryGate').classList.contains('is-open'));
  s.click(s.$('#confirmCancel98'));
  await sleep(120);
  ok('V98-34 취소하면 그대로 로그인 상태', !s.$('#confirmSheet').classList.contains('is-open') &&
    !s.$('#entryGate').classList.contains('is-open'));
  s.click(s.$('#settingsSheet [data-logout]'));
  await sleep(120);
  s.click(s.$('#confirmOk98'));
  await sleep(240);
  ok('V98-35 확인하면 로그아웃 — 역할 선택 화면으로', s.$('#entryGate').classList.contains('is-open') &&
    !s.$('#settingsSheet').classList.contains('is-open') && !S.window.localStorage.getItem('ttokttok_signup_v1'));

  /* 회원 탈퇴 — 안내·확인 후 초기화 */
  const W = await boot({ other_site_key: 'keep', ttokttok_kakao_v1: JSON.stringify({ id: 'k1', nickname: '현수', phone: '01012345678', role: 'customer' }) });
  const w = H(W.window, W.doc);
  w.click(w.$('[data-login="customer"]'));
  await sleep(260);
  w.click(w.$('#mpSettings'));
  await sleep(200);
  ok('V98-36 카카오 연결 상태가 설정에 보인다', /연결됨/.test(w.text('#setKakaoState98')) && /현수/.test(w.text('#setKakaoState98')),
    w.text('#setKakaoState98'));
  w.click(w.$('#setKakaoRow'));
  await sleep(160);
  ok('V98-37 카카오 연결 해제도 확인을 묻는다', w.$('#confirmSheet').classList.contains('is-open') &&
    /연결을 해제/.test(w.text('#confirmTitle')));
  w.click(w.$('#confirmOk98'));
  await sleep(160);
  ok('V98-38 해제하면 이 기기에서만 연결이 사라진다', !W.window.localStorage.getItem('ttokttok_kakao_v1') &&
    /연결 안 됨/.test(w.text('#setKakaoState98')));
  w.click(w.$('#setLeave98'));
  await sleep(160);
  ok('V98-39 회원 탈퇴는 안내·확인을 거친다', w.$('#confirmSheet').classList.contains('is-open') &&
    /회원 탈퇴할까요/.test(w.text('#confirmTitle')) && /되돌릴 수 없어요/.test(w.text('#confirmDesc')) &&
    /031-919-8577/.test(w.text('#confirmNote')) && w.$('#confirmOk98').classList.contains('is-danger'));
  const removed = W.window.__ttWipe98();
  ok('V98-40 탈퇴 초기화는 똑똑쌤 키만 지운다', removed > 0 && !W.window.localStorage.getItem('ttokttok_account_v3') &&
    !W.window.localStorage.getItem('ttokttok_saved_accounts_v1') && W.window.localStorage.getItem('other_site_key') === 'keep', String(removed));

  /* ── 4) 전 역할 상단 톱니바퀴 ──────────────────────────────── */
  ok('V98-41 고객·선생님·관리자 모두 톱니바퀴 한 번으로', !!a.$('#mpSettings') &&
    !!a.$('#tpHomeGear98') && !!a.$('#adGear98') &&
    a.$('#tpHomeGear98').closest('#screen-tp-home .page-head') && a.$('#adGear98').closest('.a91-hero-tools') &&
    ['#mpSettings', '#tpHomeGear98', '#adGear98'].every((sel) => {
      const el = a.$(sel);
      return el.getAttribute('aria-haspopup') === 'dialog' && el.getAttribute('aria-controls') === 'settingsSheet';
    }));
  ok('V98-42 톱니바퀴는 어느 역할에서든 공통 시트를 연다', /data-settings-open/.test(HTML) &&
    /window\.__ttokttokSheets\.open\('#settingsSheet'\)/.test(HTML));

  const T = await boot();
  const t = H(T.window, T.doc);
  const role = (r) => { if (T.window.__ttokttokSetRole) T.window.__ttokttokSetRole(r); };
  role('therapist');
  await sleep(220);
  t.click(t.$('#tpHomeGear98'));
  await sleep(200);
  ok('V98-43 선생님 설정 — 프로필 값·활동 지역', t.$('#settingsSheet').classList.contains('is-open') &&
    /선생님 화면/.test(t.text('#setWho98')) && t.text('#setName') === '박서준' &&
    t.text('#setAddrLabel98') === '활동 지역', t.text('#setWho98'));
  T.doc.dispatchEvent(new T.window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  await sleep(120);
  ok('V98-44 Escape로 설정이 닫힌다', !t.$('#settingsSheet').classList.contains('is-open'));
  role('admin');
  await sleep(240);
  t.click(t.$('#adGear98'));
  await sleep(200);
  ok('V98-45 관리자 설정 — 사업자 담당자·문의 번호', t.$('#settingsSheet').classList.contains('is-open') &&
    /관리자 화면/.test(t.text('#setWho98')) && /임현수/.test(t.text('#setName')) &&
    /031-/.test(t.text('#setPhone')) && /8577/.test(t.text('#setPhone')), t.text('#setWho98') + ' / ' + t.text('#setName') + ' / ' + t.text('#setPhone'));
  /* v102 · 채팅 탭의 공지·안내는 내 정보 > 고객센터로 모았다 — 설정의 공지 줄은 알림함으로 이어진다. */
  ok('V98-46 공지사항 줄이 알림함/채팅으로 이어진다', !!t.$('#setNotice98') &&
    !/chat94Notices/.test(HTML) && /id="screen-chat"/.test(HTML) && /data-chat-teacher/.test(HTML));

  /* ── 5) 10회권 정식 등록(TT_FEES) ─────────────────────────── */
  const fee = A.window.__ttokttokFees98 || {};
  ok('V98-47 TT_FEES.passList에 p10(10회 900,000원)', (function () {
    if (Array.isArray(fee.passes)) {
      const p = fee.passes().filter((x) => x.id === 'p10')[0];
      return !!p && p.price === 900000 && p.sessions === 10 && p.perValue === 90000;
    }
    return /p10: \{ name: '10회권', sessions: 10, price: 900000, listPrice: 900000/.test(HTML) &&
      /return \['p1', 'p4', 'p8', 'p10', 'p12'\]\.map/.test(HTML);
  })(), JSON.stringify(fee.passes ? fee.passes().map((x) => x.price) : 'no-hook'));
  ok('V98-48 10회권 포인트 5%(45,000P) — p10 한 곳에서', /pointRateOf\('p10'\)/.test(HTML) &&
    /p10: 0\.05/.test(HTML) && /TT97_PASS\.points = Math\.round\(TT97_PASS\.price \* TT97_PASS\.pointPct\)/.test(HTML) &&
    /var f = TT_FEES\.passOf\('p10'\)/.test(HTML));
  ok('V98-49 예약 마법사 목록에는 10회권을 넣지 않는다(결제 단위 섞임 방지)', /\[TT_FEES\.passOf\('eval'\)\]\.concat\(TT_FEES\.passList\(\)\.filter\(function \(x\) \{ return x\.id !== 'p10'; \}\)/.test(HTML) &&
    /return \['p1', 'p4', 'p8', 'p10', 'p12'\]\.map/.test(HTML));
  ok('V98-49b 10회권 구매 시트는 TT_FEES의 p10 값을 그대로 쓴다', /var f = TT_FEES\.passOf\('p10'\)/.test(HTML) &&
    /passId: 'p10', name: f\.name, sessions: f\.sessions, price: f\.price, per: f\.perValue/.test(HTML));
  ok('V98-50 요금 안내 표에도 10회권(live: 1·10회권)', /function priceTable\(\)[\s\S]{0,200}livePassList142\(\)/.test(HTML) && /function livePassList142\(\) \{ var l = TT_FEES\.passList\(\)/.test(HTML));

  /* ── 6) 불변·예산 ─────────────────────────────────────────── */
  ok('V98-51 불변 — 90,000/70,000/15,000·사업자 정보', /90,000/.test(HTML) && /70,000/.test(HTML) && /15,000/.test(HTML) &&
    /225-05-54959/.test(HTML) && /제 2026-경기파주-4962 호/.test(HTML));
  ok('V98-52 수케어 표기 0건', (HTML.match(/수케어/g) || []).length === 0);
  ok('V98-53 실결제·실발송 하지 않는다', !/실제로 결제되었습니다|발송했습니다/.test(HTML));
  const v98css = STYLE.slice(STYLE.indexOf('v98 · 카카오 로그인'), STYLE.indexOf('107. v107') > 0 ? STYLE.indexOf('107. v107') : undefined);
  ok('V98-54 v98 CSS는 토큰만(색·글자 리터럴 없음)', v98css.length > 800 &&
    !/#[0-9A-Fa-f]{6}/.test(v98css) && !/font-size:\s*[\d.]+px/.test(v98css));
  ok('V98-55 CSS·HTML 예산', STYLE.length <= 557500 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    STYLE.length + '/' + Buffer.byteLength(HTML, 'utf8'));

  console.log('\n=== v98 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); }
  process.exit(fails.length ? 1 : 0);
})();

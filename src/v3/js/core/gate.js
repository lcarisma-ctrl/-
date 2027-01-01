// 똑똑쌤 v3 — v164 시작 게이트(미니멀 로그인 첫 화면) · v161 인트로 · 로그인/가입 시트 · 처음 안내(튜토리얼)
//   · 인트로: v158 runIntro() 이식 — 세션당 1회, ?intro=1 강제 / ?intro=0 끔, prefers-reduced-motion 시 숨김
//   · 게이트: v158 #entryGate 계승 → v164 미니멀(흰 배경 · 3D 집 아이콘 · 카카오·휴대폰 2버튼 + 둘러보기/선생님/약관 점선 링크)
//   · 로그인 시트: v158 auth64·signupFlow 이식 — 카카오(인가코드 리다이렉트 → /api/kakao/token → 프로필) + 휴대폰 OTP 3단계 + 약관 동의 기록
import { icon } from '../icons.js';
import {
  requestOtp, verifyOtp, otpErrorText, normPhone, fmtPhone, maskPhone, digits, accountRole,
  sessionToken, sessionPhone, readSession, readSignup, saveSignup,
  readSavedAccounts, upsertSavedAccount, readKakao, saveKakao, kakaoIntentTake, startKakaoAuthorize, exchangeKakaoCode,
  appendConsent, currentSession, writeKakaoSession, linkKakaoPending,
} from './auth.js';
import { api } from './api.js';
import { TUTORIAL_STEPS, BRAND, FONT_SCALES, escHtml } from '../data.js';
import { live, refreshServerState } from './live.js';

let ctxRef = null;
let gateBound = false;
const INTRO_KEY = 'ttokttok_intro_v41';
const GATE_KEY = 'ttokttok_gate_v161';

function qs(name) {
  try { return new URLSearchParams(location.search).get(name); } catch (_) { return null; }
}
function reduceMotion() {
  try { return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (_) { return false; }
}
function isBot() { try { return !!navigator.webdriver; } catch (_) { return false; } }

/* ---------- 1) 인트로 (v158 runIntro 이식) ---------- */
/* v229 — head 인라인 스크립트가 첫 페인트 전에 인트로를 켜고(window.__ttIntroAt229) 게이트는 그 아래에 이미 그려 둔다.
   여기서는 그 시각부터 남은 시간만 재고, 끝나면 페이드 뒤 onDone(게이트 상태 확정)을 부른다. */
export const INTRO_MS = 2100;
export function runIntro(onDone) {
  const el = document.getElementById('intro');
  if (!el) return false;
  const force = qs('intro') === '1' || qs('intro') === 'yes';
  const off = qs('intro') === '0';
  let seen = false;
  try { seen = sessionStorage.getItem(INTRO_KEY) === '1'; } catch (_) {}
  const preAt = Number(window.__ttIntroAt229 || 0);
  if (preAt) {
    if (!force && (off || reduceMotion() || isBot())) return false;
  } else if (!force && (off || reduceMotion() || isBot() || seen)) return false;
  if (!preAt) {
    try { el.hidden = false; el.classList.remove('is-done'); } catch (_) { return false; }
    try { document.documentElement.classList.add('intro-on'); } catch (_) {}
    try { sessionStorage.setItem(INTRO_KEY, '1'); } catch (_) {}
    try { window.__ttIntroAt229 = Date.now(); } catch (_) {}
  }
  let done = false;
  let timer = null;
  const finish = () => {
    if (done) return;
    done = true;
    if (timer) { clearTimeout(timer); timer = null; }
    el.classList.add('is-done');
    /* v198 — 스플래시 페이드가 끝나고 완전히 사라진 뒤에 시작 게이트를 연다(스플래시·게이트 겹침 방지) */
    setTimeout(() => {
      try { el.hidden = true; } catch (_) {}
      try { document.documentElement.classList.remove('intro-on'); } catch (_) {}
      try { if (typeof onDone === 'function') onDone(); } catch (_) {}
    }, 340);
  };
  const at = Number(window.__ttIntroAt229) || Date.now();
  timer = setTimeout(finish, Math.max(0, INTRO_MS - (Date.now() - at)));
  try {
    document.addEventListener('pointerdown', finish, { once: true, passive: true });
    document.addEventListener('keydown', finish, { once: true });
    document.addEventListener('wheel', finish, { once: true, passive: true });
  } catch (_) {}
  try { window.__ttokttokIntro161 = { at, duration: INTRO_MS }; } catch (_) {}
  return true;
}

/* ---------- 2) 시작 게이트 (v158 #entryGate 계승) ---------- */
export function gateSkipped() {
  if (qs('gate') === '0') return true;
  try { return sessionStorage.getItem(GATE_KEY) === '1'; } catch (_) { return false; }
}
/* v218 — 게이트가 열려 있는 동안 뒤 앱을 완전히 숨긴다: Tab·스크린리더·클릭 모두 차단 */
function setBgInert(on) {
  const els = [document.getElementById('app'), document.getElementById('stageSteps'), document.querySelector('.stage__copy')];
  els.forEach((el) => {
    if (!el) return;
    if (on) { el.setAttribute('inert', ''); el.setAttribute('aria-hidden', 'true'); }
    else { el.removeAttribute('inert'); el.removeAttribute('aria-hidden'); }
  });
}
export function showGate() {
  const el = document.getElementById('entryGate');
  if (!el) return;
  /* v229 — head 가 첫 페인트 전에 gate-skip 을 걸었을 수 있으니 걷어낸다 */
  try { document.documentElement.classList.remove('gate-skip'); } catch (_) {}
  el.hidden = false;
  document.documentElement.classList.add('gate-open');
  setBgInert(true);
  setTimeout(() => { try { if (el.hidden) return; el.focus({ preventScroll: true }); } catch (_) {} }, 80);
  try { window.__ttokttokGate161 = { open: true }; } catch (_) {}
}
/* v170 — 로그아웃 시 '이 세션은 게이트를 통과했다' 표시를 지워, 다음 화면에서 기본 로그인 첫 화면(#entryGate)이 다시 뜨게 한다 */
export function resetGateSkip() {
  try { sessionStorage.removeItem(GATE_KEY); } catch (_) {}
  try { window.__ttokttokGate161 = { open: false, skipped: false }; } catch (_) {}
}
export function hideGate(markSkipped) {
  const el = document.getElementById('entryGate');
  if (el) el.hidden = true;
  document.documentElement.classList.remove('gate-open');
  try { document.documentElement.classList.add('gate-skip'); } catch (_) {}
  setBgInert(false);
  if (markSkipped) { try { sessionStorage.setItem(GATE_KEY, '1'); } catch (_) {} }
  try { window.__ttokttokGate161 = { open: false }; } catch (_) {}
}
export function maybeShowGate(ctx) {
  if (ctx.user().loggedIn || gateSkipped()) {
    const el = document.getElementById('entryGate');
    if (el) el.hidden = true;
    try { document.documentElement.classList.add('gate-skip'); } catch (_) {}
    return false;
  }
  showGate();
  return true;
}

/* ---------- 3) 로그인/가입 시트 (v158 auth64 · signupFlow) ---------- */
const A = {
  open: false, intent: 'login', mode: '', step: 1, phone: '', code: ['', '', '', '', '', ''],
  name: '', busy: false, err: '', marketing: false, consentOpen: false, required: false,
  kakao: null, role: 'customer', errKakao: '', sentAt: 0, timer: null,
  /* v166 — OTP 가 필요한 시점(예약 제출 · 번호 연결)을 구분한다 */
  purpose: '', onVerified: null,
};

function setStepNo(txt) { const e = document.getElementById('authStepNo'); if (e) e.textContent = txt || ''; }
function paintBars(step) {
  document.querySelectorAll('#authSheet [data-bar]').forEach((b) => {
    const n = Number(b.dataset.bar);
    b.classList.toggle('is-on', n <= step);
  });
}

function savedAccountsHtml() {
  const list = readSavedAccounts();
  if (!list.length) return '';
  return `<div class="saved-accounts" id="savedAccounts"><p class="saved-title">최근 로그인 계정</p>`
    + list.map((a) => `<button class="saved-acc" type="button" data-saved-acc="${escHtml(a.phone)}"><b>${escHtml(a.name || '회원')}</b><span>${maskPhone(a.phone)}${a.role === 'therapist' || a.role === 'teacher' ? ' · 선생님' : ''}</span></button>`).join('')
    + '</div>';
}

function renderAuth() {
  const body = document.getElementById('authBody');
  if (!body) return;
  const sheet = document.getElementById('authSheet');
  if (sheet) sheet.dataset.mode = A.mode || 'login';
  const lead = (title, desc, tip) => `<div class="auth-lead"><span class="auth-mark"><img src="assets/logo-180.png" alt="" decoding="async"></span>`
    + `<h2 id="authTitle">${title}</h2><p>${desc}</p>${tip === false ? '' : '<p class="auth-tip">지금 시작하면 첫 1:1 방문 평가는 무료</p>'}</div>`;

  let html = '';
  if (A.mode === 'kakao-role') {
    setStepNo(''); paintBars(0);
    const nick = (A.kakao && A.kakao.nickname) ? `${escHtml(A.kakao.nickname)} 님, 반가워요. ` : '';
    html = `<div class="auth-lead"><span class="auth-mark"><img src="assets/logo-180.png" alt="" decoding="async"></span>`
      + `<h2 id="authTitle">어떤 화면으로 시작할까요?</h2><p>${nick}역할을 고르면 휴대폰 본인확인 한 번으로 끝나요.</p></div>`
      + '<div class="kr-list">'
      + '<button class="kr-btn" type="button" data-kakao-role="customer"><span class="kr-ico">' + icon('user', { size: 22, stroke: 2 }) + '</span><span><b>고객으로 시작</b><span>선생님 찾기 · 예약 · 방문 운동 일지</span></span></button>'
      + '<button class="kr-btn" type="button" data-kakao-role="therapist"><span class="kr-ico">' + icon('verified', { size: 22, stroke: 2 }) + '</span><span><b>선생님으로 시작</b><span>방문 요청 · 일정 · 정산 · 일지 작성</span></span></button>'
      + '</div>'
      + '<p class="auth-note">이 기기에서는 30일 동안 다시 로그인하지 않아요.</p>'
      + '<button class="auth-link" type="button" data-auth="reset">다른 방법으로 시작</button>';
  } else if (A.mode === 'phone' && A.step === 1) {
    setStepNo('1 / 3'); paintBars(1);
    const kk = A.kakao || readKakao();
    const pTitle = A.purpose === 'reauth' ? '본인확인을 한 번 더 해 주세요'
      : (A.purpose === 'booking' ? '휴대폰 본인확인 한 번만'
        : (A.purpose === 'link' ? '휴대폰 번호 연결하기' : (A.intent === 'teacher' ? '선생님 로그인' : '똑똑쌤 시작하기')));
    const pDesc = A.purpose === 'reauth' ? '보안을 위해 일정 시간이 지나면 한 번 더 확인해요. 같은 번호로 인증번호를 받아 주세요.'
      : (A.purpose === 'booking' ? '예약을 마치려면 예약자 번호로 본인확인만 해 주세요. 다음부터는 카카오로 바로 로그인돼요.'
        : (A.purpose === 'link' ? '번호를 확인하면 다음부터 카카오로 바로 로그인돼요.'
          : (A.intent === 'teacher' ? '선생님 계정 휴대폰 번호로 인증하세요.' : '카카오톡이나 휴대폰 번호, 편한 방법으로 시작하세요.')));
    const kakaoNote = kk ? `<p class="auth-note">${kk.nickname ? escHtml(kk.nickname) + ' 님, ' : ''}${A.purpose === 'booking' ? '본인확인만 하면 예약이 이어져요.' : (A.purpose === 'link' ? '번호를 연결하면 다음부터 카카오로 바로 로그인돼요.' : `휴대폰 본인확인만 하면 ${A.role === 'therapist' ? '선생님' : '고객'} 화면으로 시작해요.`)}</p>` : '';
    html = lead(pTitle, pDesc, A.intent === 'teacher' ? false : !A.purpose)
      + kakaoNote
      + savedAccountsHtml()
      + `<div class="field${A.err ? ' invalid' : ''}" id="fAuthPhone"><label for="authPhone">휴대폰 번호</label>`
      + `<input id="authPhone" type="tel" inputmode="numeric" autocomplete="tel" placeholder="010-0000-0000" value="${A.phone ? fmtPhone(A.phone) : ''}">`
      + '<p class="err">휴대폰 번호를 정확히 입력해 주세요</p></div>'
      + `<p class="auth-err" id="authErr" role="alert">${A.err || ''}</p>`
      + `<button class="btn" type="button" id="authSend" ${A.busy ? 'disabled' : ''}>${A.busy ? '인증번호 보내는 중…' : '인증번호 받기'}</button>`
      + '<p class="auth-note">이미 쓰고 계신 번호라면 그대로 이어져요. 인증 문자는 1회만 보내 드려요.</p>'
      + (A.intent === 'teacher' || A.purpose ? '' : '<p class="auth-note">선생님이신가요? <button class="auth-link" type="button" data-auth="teacher">선생님 로그인</button></p>');
  } else if (A.mode === 'phone' && A.step === 2) {
    setStepNo('2 / 3'); paintBars(2);
    const cells = A.code.map((d, i) => `<input type="text" inputmode="numeric" maxlength="1" autocomplete="one-time-code" spellcheck="false" data-otp-digit="${i}" value="${d}" aria-label="인증번호 ${i + 1}번째 자리">`).join('');
    html = `<div class="auth-lead"><h2 id="authTitle">문자로 온 6자리를 입력해 주세요</h2><p><b>${maskPhone(A.phone)}</b>로 인증번호를 보냈어요. 문자를 확인해 주세요.</p></div>`
      + `<div class="otp-box" id="authOtpBox" role="group" aria-label="인증번호 6자리">${cells}</div>`
      + `<p class="auth-err" id="authErr" role="alert">${A.err || ''}</p>`
      + `<p class="auth-timer" id="authTimer"></p>`
      + `<button class="btn" type="button" id="authVerify" ${A.busy ? 'disabled' : ''}>${A.busy ? '확인 중…' : '인증하고 계속하기'}</button>`
      + '<div class="auth-links"><button class="auth-link" type="button" data-auth="resend" id="authResend">인증번호 다시 받기</button><button class="auth-link" type="button" data-auth="editPhone">번호 바꾸기</button></div>';
  } else if (A.mode === 'phone' && A.step === 3) {
    setStepNo('3 / 3'); paintBars(3);
    const items = [
      ['terms', '이용약관 동의', '필수'],
      ['privacy', '개인정보 수집·이용 동의', '필수'],
    ];
    html = `<div class="auth-lead"><h2 id="authTitle">이름만 알려 주세요</h2><p>예약할 때 선생님이 뵐 이름이에요.</p></div>`
      + `<div class="field${A.err && !A.nameOk ? ' invalid' : ''}" id="fAuthName"><label for="authName">이름</label>`
      + `<input id="authName" type="text" maxlength="20" autocomplete="name" placeholder="예: 홍길동" value="${escHtml(A.name)}">`
      + '<p class="err">이름을 2자 이상 입력해 주세요</p></div>'
      + '<div class="auth-consent">'
      + `<button class="auth-consent-head" type="button" id="authConsentToggle" aria-expanded="${A.consentOpen}">${icon('doc', { size: 18, stroke: 2 })}<span>이용약관·개인정보 수집·이용 동의 <em>필수</em></span>${icon('chev-down', { size: 16, stroke: 2 })}</button>`
      + `<div class="auth-consent-body" id="authConsentBody" ${A.consentOpen ? '' : 'hidden'}>`
      + '<h4>이용약관 (필수)</h4><p>똑똑쌤은 1:1 방문 운동 프로그램을 직접 판매·제공하는 사업자이며 의료기관이 아닙니다. 요금·취소·환불 기준은 예약 화면에 표시합니다.</p>'
      + '<h4>개인정보 수집·이용 (필수)</h4><p>이름·휴대폰 번호를 회원 확인과 예약 안내에 씁니다. 앱에서 탈퇴하면 이 기기와 서버에 남은 기록을 바로 지우며, 전화·이메일로 요청하면 30일 안에 지웁니다.</p>'
      + '<p class="auth-note">전문 안내: <a href="pages/privacy.html" target="_blank" rel="noopener noreferrer">개인정보 처리방침(v1.2)</a> · <a href="pages/account-deletion.html" target="_blank" rel="noopener noreferrer">계정 삭제 안내</a></p>'
      + '</div></div>'
      + `<button class="auth-opt" type="button" id="authMarketing" aria-pressed="${A.marketing}"><span class="chk">${icon('check', { size: 13, stroke: 3 })}</span><span>광고성 정보 받기 (선택)<small>안 받아도 괜찮아요 · 언제든 끌 수 있어요</small></span></button>`
      + `<label class="auth-req" for="authRequired"><input type="checkbox" id="authRequired" ${A.required ? 'checked' : ''}><span>이용약관과 개인정보 수집·이용(필수 2개)에 동의해요 <em>만 14세 이상</em></span></label>`
      + `<p class="auth-err" id="authErr" role="alert">${A.err || ''}</p>`
      + `<button class="btn" type="button" id="authStart" ${A.busy ? 'disabled' : ''}>${A.busy ? '가입 처리 중…' : '동의하고 시작하기'}</button>`;
  } else {
    // 카카오 + 휴대폰 첫 화면
    setStepNo(''); paintBars(0);
    html = lead(A.intent === 'teacher' ? '선생님 로그인' : '똑똑쌤 시작하기', A.intent === 'teacher' ? '지원서에 등록한 휴대폰 번호나 카카오로 선생님 화면에 로그인하세요.' : '카카오톡이나 휴대폰 번호, 편한 방법으로 시작하세요.', A.intent === 'teacher' ? false : undefined)
      + `<button class="kk-btn" type="button" id="authKakao" ${A.busy ? 'disabled' : ''} aria-label="카카오로 시작하기"><span class="kk-sym" aria-hidden="true"><svg viewBox="0 0 24 24" focusable="false"><path fill="currentColor" d="M12 3.2c-5.1 0-9.2 3.2-9.2 7.2 0 2.6 1.7 4.8 4.3 6.1l-1.1 4c-.1.4.3.7.6.5l4.7-3.1c.2 0 .4.1.7.1 5.1 0 9.2-3.2 9.2-7.2S17.1 3.2 12 3.2z"/></svg></span><span>카카오로 시작하기</span></button>`
      + `<p class="kk-or" aria-hidden="true"><span>또는</span></p>`
      + `<button class="btn line" type="button" id="authPhoneStart">휴대폰 번호로 시작하기</button>`
      + (A.errKakao ? `<p class="auth-err" role="alert">${A.errKakao}</p>` : '')
      + `<p class="auth-note">${A.intent === 'teacher' ? '선생님 계정은 지원서에 등록한 휴대폰 번호로 인증해요.' : '로그인하면 예약 상태·기록·채팅이 이 기기와 서버에 이어져요.'}</p>`;
  }

  body.innerHTML = html;
  body.scrollTop = 0;

  const $ = (id) => body.querySelector('#' + id);
  if (A.mode === '' || !A.mode) {
    const k = $('authKakao'); if (k) k.addEventListener('click', startKakao);
    const p = $('authPhoneStart'); if (p) p.addEventListener('click', () => { A.mode = 'phone'; A.step = 1; A.err = ''; drawAndFocus(); });
  } else if (A.mode === 'kakao-role') {
    body.querySelectorAll('[data-kakao-role]').forEach((b) => b.addEventListener('click', () => {
      A.role = b.dataset.kakaoRole === 'therapist' ? 'therapist' : 'customer';
      A.mode = 'phone'; A.step = 1; A.err = '';
      if (A.role === 'therapist') A.intent = 'teacher';
      drawAndFocus();
    }));
    const r = body.querySelector('[data-auth="reset"]');
    if (r) r.addEventListener('click', () => { A.kakao = null; A.role = 'customer'; A.mode = ''; A.errKakao = ''; renderAuth(); });
  } else if (A.mode === 'phone' && A.step === 1) {
    const inp = $('authPhone');
    if (inp) {
      /* v176 — 번호를 고쳐 입력하면 이전 오류(필드 빨간 테두리·오류 문구)를 즉시 지운다 */
      inp.addEventListener('input', () => {
        A.phone = digits(inp.value).slice(0, 11);
        inp.value = fmtPhone(inp.value);
        const wrapEl = document.getElementById('fAuthPhone');
        if (wrapEl && wrapEl.classList.contains('invalid')) wrapEl.classList.remove('invalid');
        if (A.err) {
          A.err = '';
          const eEl = document.getElementById('authErr');
          if (eEl) eEl.textContent = '';
        }
      });
      inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') sendOtp(); });
    }
    const send = $('authSend'); if (send) send.addEventListener('click', sendOtp);
    body.querySelectorAll('[data-saved-acc]').forEach((b) => b.addEventListener('click', () => {
      A.phone = normPhone(b.dataset.savedAcc); A.err = ''; renderAuth();
      const i2 = $('authPhone'); if (i2) { i2.value = fmtPhone(A.phone); }
    }));
    const tl = body.querySelector('[data-auth="teacher"]');
    if (tl) tl.addEventListener('click', () => { A.intent = 'teacher'; A.mode = 'phone'; A.step = 1; A.err = ''; renderAuth(); });
  } else if (A.mode === 'phone' && A.step === 2) {
    const cells = Array.from(body.querySelectorAll('[data-otp-digit]'));
    cells.forEach((c, i) => {
      c.addEventListener('input', () => {
        const d = digits(c.value);
        if (d.length > 1) { fillOtp(d, i); return; }
        A.code[i] = d.slice(0, 1); c.value = A.code[i];
        if (d && i < cells.length - 1) cells[i + 1].focus();
        updateVerifyBtn();
      });
      c.addEventListener('keydown', (e) => {
        if (e.key === 'Backspace') {
          e.preventDefault();
          if (A.code[i]) { A.code[i] = ''; c.value = ''; }
          else if (i > 0) { A.code[i - 1] = ''; cells[i - 1].value = ''; cells[i - 1].focus(); }
          updateVerifyBtn();
        } else if (e.key === 'Enter') { if (A.code.join('').length === 6) verifyAndContinue(); }
      });
      c.addEventListener('paste', (e) => {
        const cd = e.clipboardData || window.clipboardData;
        const t = cd && cd.getData ? digits(cd.getData('text') || '') : '';
        if (t) { e.preventDefault(); fillOtp(t, t.length >= 6 ? 0 : i); }
      });
      c.addEventListener('focus', () => { try { c.select(); } catch (_) {} });
    });
    const vb = $('authVerify'); if (vb) vb.addEventListener('click', verifyAndContinue);
    const rb = $('authResend'); if (rb) rb.addEventListener('click', resendOtp);
    const eb = body.querySelector('[data-auth="editPhone"]');
    if (eb) eb.addEventListener('click', () => { stopTimer(); A.step = 1; A.err = ''; A.code = ['', '', '', '', '', '']; renderAuth(); });
    updateVerifyBtn();
    startTimer();
    setTimeout(() => { const first = cells.find((c) => !c.value) || cells[0]; if (first) { try { first.focus({ preventScroll: true }); } catch (_) {} } }, 60);
  } else if (A.mode === 'phone' && A.step === 3) {
    const inp = $('authName');
    if (inp) inp.addEventListener('input', () => { A.name = inp.value; });
    const ct = $('authConsentToggle');
    if (ct) ct.addEventListener('click', () => { A.consentOpen = !A.consentOpen; renderAuth(); });
    const mk = $('authMarketing');
    if (mk) mk.addEventListener('click', () => { A.marketing = !A.marketing; mk.setAttribute('aria-pressed', String(A.marketing)); });
    const req = $('authRequired');
    if (req) req.addEventListener('change', () => { A.required = req.checked; });
    const st = $('authStart'); if (st) st.addEventListener('click', finishSignup);
  }
}

function drawAndFocus() {
  renderAuth();
  if (A.mode === 'phone' && A.step === 1) {
    const i = document.getElementById('authPhone');
    if (i) setTimeout(() => { try { i.focus({ preventScroll: true }); } catch (_) {} }, 60);
  }
}

function fillOtp(d, start) {
  const body = document.getElementById('authBody');
  if (!body) return;
  const cells = Array.from(body.querySelectorAll('[data-otp-digit]'));
  const from = Math.max(0, Math.min(5, start || 0));
  for (let i = 0; i < d.length && from + i < 6; i += 1) A.code[from + i] = d.charAt(i);
  cells.forEach((c, i) => { c.value = A.code[i] || ''; });
  const next = cells[Math.min(5, from + d.length)]; if (next) next.focus();
  updateVerifyBtn();
}
function updateVerifyBtn() {
  const vb = document.getElementById('authVerify');
  if (vb) vb.disabled = A.busy || A.code.join('').length !== 6;
}
let _timer = null;
function stopTimer() { if (_timer) { clearInterval(_timer); _timer = null; } }
function startTimer() {
  stopTimer();
  const el = document.getElementById('authTimer');
  if (!el) return;
  const tick = () => {
    const left = Math.max(0, 180 - Math.floor((Date.now() - A.sentAt) / 1000));
    const m = Math.floor(left / 60); const s = left % 60;
    el.textContent = left > 0 ? `남은 시간 ${m}:${s < 10 ? '0' : ''}${s}` : '인증번호가 만료됐어요. 다시 받아 주세요.';
    if (left <= 0) stopTimer();
  };
  tick();
  _timer = setInterval(tick, 1000);
}

function sendOtp() {
  if (A.busy) return;
  const inp = document.getElementById('authPhone');
  const p = normPhone((inp && inp.value) || A.phone || '');
  const ok = /^01[0-9]\d{8,9}$/.test(p);
  const wrap = document.getElementById('fAuthPhone');
  if (wrap) wrap.classList.toggle('invalid', !ok);
  if (!ok) {
    /* v176 — 형식 오류 문구가 오류 상태에 남지 않도록 상태를 분명히 하고 번호 칸으로 초점을 돌린다 */
    A.err = '휴대폰 번호를 정확히 입력해 주세요. (예: 010-1234-5678)';
    const eEl = document.getElementById('authErr');
    if (eEl) eEl.textContent = A.err;
    if (inp) { try { inp.focus({ preventScroll: true }); } catch (_) {} }
    return;
  }
  A.phone = p; A.busy = true; A.err = '';
  renderAuth();
  requestOtp(p).then(() => {
    A.busy = false; A.step = 2; A.sentAt = Date.now(); A.code = ['', '', '', '', '', '']; A.err = '';
    renderAuth();
    if (ctxRef) ctxRef.toast('인증번호를 보냈어요. 문자를 확인해 주세요');
  }).catch((err) => { A.busy = false; A.err = otpErrorText(err, 'send'); renderAuth(); });
}
function resendOtp() {
  if (A.busy) return;
  A.busy = true; A.err = ''; renderAuth();
  requestOtp(A.phone).then(() => { A.busy = false; A.sentAt = Date.now(); A.err = ''; renderAuth(); if (ctxRef) ctxRef.toast('인증번호를 다시 보냈어요'); })
    .catch((err) => { A.busy = false; A.err = otpErrorText(err, 'send'); renderAuth(); });
}
/* v166 — OTP 인증이 끝나면 보관 중인 kakao proof 로 서버에 kakao_id ↔ phone 연결을 자동 요청 */
function linkKakaoAfterOtp(phone, sess) {
  const k = readKakao();
  if (!k || !k.id || !k.proof) return;
  linkKakaoPending(sess && sess.token, phone).then((linked) => {
    if (!linked) return;
    try { window.__ttokttokKakao166 = Object.assign({}, window.__ttokttokKakao166 || {}, { linked: true, id: linked.id, phone: linked.phone }); } catch (_) {}
    if (ctxRef) { try { ctxRef.toast('카카오 계정에 휴대폰 번호를 연결했어요'); } catch (_) {} }
  });
}

function verifyAndContinue() {
  if (A.busy) return;
  const code = A.code.join('');
  if (code.length !== 6) return;
  A.busy = true; A.err = ''; renderAuth();
  verifyOtp(A.phone, code).then((sess) => {
    A.busy = false; stopTimer();
    const role = accountRole(A.phone, sess);
    linkKakaoAfterOtp(A.phone, sess);
    /* v166 — 예약 확정/결제 직전 본인확인: 이름·약관 단계 없이 인증만 마치고 예약을 이어간다 */
    if (A.purpose === 'booking') {
      if (!A.name) A.name = (A.kakao && A.kakao.nickname) || (readKakao() || {}).nickname || (ctxRef && ctxRef.state.profileName) || (ctxRef && ctxRef.state.booking && ctxRef.state.booking.name) || '회원';
      finishAuth(role, sess, { stay: true, booking: true });
      return;
    }
    /* v172 — 서버 토큰(30분) 만료로 인증이 필요한 동작(일정 변경·취소·후기)이 401을 받으면
       재인증 후 원래 동작을 이어서 실행한다 */
    if (A.purpose === 'reauth') {
      const cb = A.onVerified; A.onVerified = null;
      finishAuth(role, sess, { stay: true });
      if (cb) { try { cb(sess); } catch (_) {} }
      return;
    }
    if (role === 'admin' || role === 'teacher') { finishAuth(role, sess); return; }
    A.role = 'customer';
    A.step = 3; A.err = '';
    if (!A.name) A.name = (A.kakao && A.kakao.nickname) || (readKakao() || {}).nickname || (ctxRef && ctxRef.state.profileName) || '';
    renderAuth();
    const n = document.getElementById('authName'); if (n) { try { n.focus({ preventScroll: true }); } catch (_) {} }
  }).catch((err) => { A.busy = false; A.err = otpErrorText(err, 'verify'); renderAuth(); });
}

function finishSignup() {
  if (A.busy) return;
  const inp = document.getElementById('authName');
  const name = String((inp && inp.value) || A.name || '').trim();
  const okName = name.length >= 2;
  const w = document.getElementById('fAuthName'); if (w) w.classList.toggle('invalid', !okName);
  if (!okName) { A.err = '이름을 2자 이상 입력해 주세요'; const e = document.getElementById('authErr'); if (e) e.textContent = A.err; return; }
  if (!A.required) { A.err = '이용약관과 개인정보 수집·이용(필수)에 동의해 주세요'; const e2 = document.getElementById('authErr'); if (e2) e2.textContent = A.err; return; }
  A.name = name; A.busy = true; A.err = ''; renderAuth();
  const role = A.intent === 'teacher' || A.role === 'therapist' ? 'teacher' : 'customer';
  setTimeout(() => { finishAuth(role, currentSession() || null, { signup: true }); }, 30);
}

function finishAuth(role, sess, opts) {
  const o = opts || {};
  A.busy = false;
  if (ctxRef && ctxRef.state) {
    const st = ctxRef.state;
    st.profileName = A.name || st.profileName || '회원';
    const signupRole = role === 'teacher' ? 'therapist' : role;
    saveSignup(A.phone, A.name || '');
    try { localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: A.phone, role: signupRole, name: st.profileName, at: new Date().toISOString() })); } catch (_) {}
    upsertSavedAccount(A.phone, st.profileName, signupRole);
    if (o.signup) {
      appendConsent(st, 'signup', { phone: authPhoneMask(A.phone), terms: true, privacy: true, marketing: !!A.marketing, channel: A.kakao ? 'kakao' : 'phone' });
    }
    if (A.kakao && A.kakao.id) {
      const cur = readKakao();
      const same = !!(cur && cur.id === A.kakao.id);
      saveKakao({ id: A.kakao.id, nickname: A.kakao.nickname || st.profileName, phone: A.phone, role: signupRole, linked: !!(same && cur.linked), linkedAt: (same && cur.linkedAt) || new Date().toISOString() });
    }
    if (o.booking && st.booking) {
      /* v166 — 예약 본인확인에서 인증한 번호를 예약 번호로 맞춘다 */
      st.booking.phone = fmtPhone(A.phone);
      if (!st.booking.name && A.name) st.booking.name = A.name;
    }
    ctxRef.save();
  }
  hideGate(true);
  closeAuth();
  if (ctxRef) {
    ctxRef.syncMine(false);
    refreshServerState(ctxRef).then((r) => { if (r && r.fresh) { try { ctxRef.rerenderSoon ? ctxRef.rerenderSoon() : ctxRef.rerender(); } catch (_) {} } }).catch(() => {});
    ctxRef.rerender();
  }
  if (o.stay) {
    if (ctxRef) ctxRef.toast(o.booking ? '본인확인이 끝났어요. 예약을 이어서 진행할게요' : '인증됐어요');
    return;
  }
  if (role === 'admin') {
    if (ctxRef) ctxRef.toast('관리자 계정으로 로그인했어요. 운영 콘솔로 이동합니다');
    setTimeout(() => { try { location.href = 'ops.html?v=256#screen=admin'; } catch (_) {} }, 500);
    return;
  }
  if (role === 'teacher') {
    if (ctxRef) ctxRef.toast('선생님 계정으로 로그인했어요. 선생님 화면으로 이동합니다');
    setTimeout(() => { try { location.href = 'ops.html?v=256#screen=tp-home'; } catch (_) {} }, 500);
    return;
  }
  if (ctxRef) ctxRef.toast(o.signup ? `${A.name} 님, 가입을 마쳤어요` : '로그인됐어요');
}
function authPhoneMask(p) { const d = digits(p); return d.length >= 7 ? `${d.slice(0, 3)}-****-${d.slice(-4)}` : '****'; }

/* 카카오 — 인가코드 리다이렉트 → 서버(/api/kakao/token) 토큰 교환 → 역할 선택 → 휴대폰 본인확인 */
function startKakao() {
  if (A.busy) return;
  A.busy = true; A.errKakao = '';
  renderAuth();
  startKakaoAuthorize(A.intent === 'teacher' ? 'teacher' : 'login').then((r) => {
    if (!r.ok) {
      A.busy = false;
      A.errKakao = r.error === 'sdk_unavailable'
        ? '카카오 로그인을 불러오지 못했어요. 잠시 뒤 다시 시도하거나 휴대폰 번호로 시작해 주세요.'
        : '카카오 로그인 화면을 열지 못했어요. 잠시 뒤 다시 시도해 주세요.';
      renderAuth();
      return;
    }
    // authorize 가 페이지를 이동시킨다. 돌아오지 않으면 잠금을 푼다.
    setTimeout(() => { if (A.open) { A.busy = false; try { renderAuth(); } catch (_) {} } }, 6000);
  }).catch(() => { A.busy = false; A.errKakao = '카카오 로그인을 불러오지 못했어요. 휴대폰 번호로 시작해 주세요.'; renderAuth(); });
}

/* 돌아온 ?code= 처리 — 앱이 뜬 뒤 한 번만.
   v166 — ① 서버가 코드를 교환해 kakao proof 를 주면 ② /api/kakao/session 으로 연결 여부 확인
         · 연결된 카카오 계정: OTP 없이 바로 세션 발급(고객=홈, 선생님/관리자=역할 화면)
         · 미연결 카카오 계정: 역할·OTP 화면 없이 바로 홈. proof 보관 → 실제 OTP 때 자동 연결 */
function _kakaoNote(phase, extra) {
  try { window.__ttokttokKakao166 = Object.assign({}, window.__ttokttokKakao166 || {}, { phase }, extra || {}); } catch (_) {}
}

function applyKakaoGuest(profile) {
  A.busy = false; A.kakao = profile; A.errKakao = '';
  saveKakao({ id: String(profile.id), nickname: String(profile.nickname || '').slice(0, 20), proof: String(profile.proof || ''), linked: false, at: new Date().toISOString() });
  if (ctxRef) {
    if (ctxRef.state) {
      ctxRef.state.profileName = String(profile.nickname || ctxRef.state.profileName || '');
      ctxRef.save();
    }
    hideGate(true);
    closeAuth();
    ctxRef.rerender();
  }
}

export function handleKakaoRedirect(ctx) {
  if (ctx) ctxRef = ctx;
  let code = '';
  try {
    const sp = new URLSearchParams(location.search);
    code = sp.get('code') || '';
    /* 토스 결제 실패 복귀(?payment=fail&code=PAY_...)를 카카오 인가코드로 오인하지 않는다 */
    if (sp.get('payment') || sp.get('paymentKey') || sp.get('orderId')) return false;
  } catch (_) {}
  if (!code) return false;
  const intent = kakaoIntentTake();
  try { history.replaceState(null, '', location.origin + location.pathname + location.hash); } catch (_) {}
  _kakaoNote('exchanging');
  exchangeKakaoCode(code).then((profile) => {
    _kakaoNote('session', { id: profile.id });
    return api.kakaoSession(profile.proof || '').then((res) => ({ profile, res })).catch(() => ({ profile, res: null }));
  }).then(({ profile, res }) => {
    A.busy = false; A.kakao = profile; A.errKakao = '';
    const linked = !!(res && res.ok === true && res.linked === true && res.token);
    const role = linked ? (res.role === 'admin' ? 'admin' : (res.role === 'teacher' ? 'teacher' : 'customer')) : 'customer';

    if (intent === 'teacher') {
      /* 선생님 로그인 의도 — 연결된 선생님/관리자 번호일 때만 OTP 없이 통과, 아니면 선생님 번호 OTP */
      if (!linked || (role !== 'teacher' && role !== 'admin')) {
        saveKakao({ id: String(profile.id), nickname: String(profile.nickname || '').slice(0, 20), proof: String(profile.proof || ''), linked: false, at: new Date().toISOString() });
        _kakaoNote('teacher_otp', { id: profile.id });
        openAuth(ctxRef, { intent: 'teacher', mode: 'phone', phone: '', kakao: profile });
        if (ctxRef) ctxRef.toast('선생님 계정 번호로 본인확인을 해 주세요');
        return;
      }
    }

    if (!linked) {
      /* 미연결 카카오 — 바로 홈. 역할 선택·OTP 화면을 띄우지 않는다 */
      applyKakaoGuest(profile);
      _kakaoNote('guest_home', { id: profile.id, nickname: profile.nickname || '' });
      if (ctxRef) ctxRef.toast(`${profile.nickname ? profile.nickname + ' 님, ' : ''}카카오 로그인됐어요`);
      return;
    }

    /* 연결된 카카오 — OTP 없이 세션 발급 */
    const sess = writeKakaoSession(res, profile);
    if (!sess) { applyKakaoGuest(profile); return; }
    const nickname = String(profile.nickname || res.nickname || '').slice(0, 20);
    if (ctxRef && ctxRef.state) {
      ctxRef.state.profileName = nickname || ctxRef.state.profileName || '회원';
      ctxRef.save();
    }
    hideGate(true);
    closeAuth();
    _kakaoNote('linked_login', { id: profile.id, role: res.role || 'user', phone: sess.phone });
    if (ctxRef) {
      ctxRef.syncMine(false);
      refreshServerState(ctxRef).then((r) => { if (r && r.fresh) { try { ctxRef.rerenderSoon ? ctxRef.rerenderSoon() : ctxRef.rerender(); } catch (_) {} } }).catch(() => {});
      ctxRef.rerender();
    }
    if (role === 'admin') {
      if (ctxRef) ctxRef.toast('관리자 계정으로 로그인했어요. 운영 콘솔로 이동합니다');
      setTimeout(() => { try { location.href = 'ops.html?v=256#screen=admin'; } catch (_) {} }, 500);
      return;
    }
    if (role === 'teacher') {
      if (ctxRef) ctxRef.toast('선생님 계정으로 로그인했어요. 선생님 화면으로 이동합니다');
      setTimeout(() => { try { location.href = 'ops.html?v=256#screen=tp-home'; } catch (_) {} }, 500);
      return;
    }
    if (ctxRef) {
      ctxRef.toast(`${nickname ? nickname + ' 님, ' : ''}카카오로 바로 로그인됐어요`);
      try { if (!location.hash) ctxRef.go('home'); } catch (_) {}
    }
  }).catch((err) => {
    A.busy = false;
    const c = String((err && err.code) || '');
    const msg = c === 'bad_code' || c === 'token_exchange_failed'
      ? '카카오 인가코드가 만료됐거나 이미 사용됐어요. 다시 시도해 주세요.'
      : (c === 'network' || c === 'timeout' ? '인터넷 연결을 확인하고 다시 시도해 주세요.' : '카카오 로그인을 마치지 못했어요. 휴대폰 번호로 시작해 주세요.');
    _kakaoNote('error', { code: c });
    openAuth(ctxRef, { intent: intent === 'teacher' ? 'teacher' : 'login' });
    A.errKakao = msg;
    renderAuth();
  });
  return true;
}

let authOpener = null;
/* v185 — 로그인 시트도 모달처럼 뒤로가기·Esc 로 먼저 닫는다.
   열 때 같은 주소의 히스토리 항목을 하나 쌓아 두고(pushState), 뒤로가기(popstate)가 오면
   그 항목을 닫는 데만 쓴다 — 뒤 화면(마이→찾기 등)이 바뀌지 않는다.
   닫기 버튼·Esc 로 닫을 때는 쌓아 둔 항목을 history.back() 으로 되돌려 히스토리를 깨끗하게 유지한다. */
let authHistUrl = '';
let authHistPushed = false;
let authPopFromClose = false;
function pushAuthHistoryEntry() {
  if (authHistPushed) return;
  try {
    const prev = (history.state && typeof history.state === 'object') ? history.state : {};
    const st = Object.assign({}, prev, { __ttAuthSheet: 1 });
    history.pushState(st, '', location.href);
    authHistUrl = location.href;
    authHistPushed = true;
  } catch (_) { authHistPushed = false; authHistUrl = ''; }
}
/* v182 — 로그인 시트가 열려 있으면 Tab 포커스가 시트 뒤 배경 화면으로 빠지지 않게 가둔다 */
document.addEventListener('keydown', (e) => {
  if (e.key !== 'Tab') return;
  const sheet = document.getElementById('authSheet');
  if (!sheet || !A.open) return;
  const list = Array.from(sheet.querySelectorAll('button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"])'))
    .filter((x) => !x.disabled && x.getClientRects().length > 0 && x.getAttribute('aria-hidden') !== 'true');
  if (!list.length) return;
  const i = list.indexOf(document.activeElement);
  if (e.shiftKey) {
    if (i <= 0) { e.preventDefault(); list[list.length - 1].focus(); }
  } else if (i === -1 || i === list.length - 1) {
    e.preventDefault(); list[0].focus();
  }
});

export function openAuth(ctx, opts) {
  ctxRef = ctx || ctxRef;
  const o = opts || {};
  if (!A.open) { try { authOpener = document.activeElement; } catch (_) { authOpener = null; } }
  A.open = true; A.mode = ''; A.step = 1; A.err = ''; A.errKakao = ''; A.busy = false; A.required = false; A.consentOpen = false;
  /* v176 — 시트를 닫았다 다시 열면 이전 번호·오류 상태를 깨끗이 비운다(번호 지정은 opts.phone 으로만)
     v182 — 번호뿐 아니라 카카오 결합·역할·이름·광고 동의도 함께 초기화해 다시 열 때 이전 상태가 남지 않는다 */
  A.phone = o.phone ? normPhone(o.phone) : '';
  A.code = ['', '', '', '', '', ''];
  A.intent = o.intent || 'login';
  A.purpose = o.purpose || '';
  A.onVerified = typeof o.onVerified === 'function' ? o.onVerified : null;
  if (!o.kakao) { A.kakao = null; }
  A.role = o.role === 'therapist' || o.role === 'teacher' ? 'therapist' : 'customer';
  A.name = '';
  A.marketing = false;
  if (o.phone) { A.mode = 'phone'; }
  if (o.mode === 'phone') { A.mode = 'phone'; A.step = 1; }
  if (o.kakao) A.kakao = o.kakao;
  const el = document.getElementById('authSheet');
  if (el) { el.hidden = false; requestAnimationFrame(() => el.classList.add('is-open')); }
  /* v232 — OTP 시트 열림 중에는 토스트를 상단에 띄워 '인증번호 받기' CTA를 가리지 않는다 */
  try { document.documentElement.classList.add('auth-open'); } catch (_) {}
  pushAuthHistoryEntry();
  renderAuth();
  setTimeout(() => {
    try {
      if (!A.open) return;
      const t = document.activeElement;
      const inside = el && el.contains(t) && t && t.id !== 'authSheet';
      if (!inside) {
        const first = document.getElementById(A.mode ? 'authBack' : 'authKakao') || document.getElementById('authBack') || document.getElementById('authCloseText');
        if (first && first.focus) first.focus({ preventScroll: true });
      }
    } catch (_) {}
  }, 60);
  try { window.__ttokttokAuthSheet161 = { open: true, intent: A.intent }; } catch (_) {}
}
export function closeAuth(fromBack) {
  stopTimer();
  const wasOpen = A.open;
  A.open = false;
  const el = document.getElementById('authSheet');
  if (el) { el.classList.remove('is-open'); el.hidden = true; }
  try { document.documentElement.classList.remove('auth-open'); } catch (_) {}
  try { if (authOpener && authOpener.isConnected && typeof authOpener.focus === 'function') authOpener.focus({ preventScroll: true }); } catch (_) {}
  authOpener = null;
  try { window.__ttokttokAuthSheet161 = { open: false }; } catch (_) {}
  /* v185 — ×·닫기·Esc 로 닫았다면 쌓아 둔 히스토리 항목을 되돌린다(뒤로가기 한 번은 시트 닫기로만 쓴다) */
  const hadEntry = authHistPushed;
  const sameUrl = !!authHistUrl && location.href === authHistUrl;
  const marker = !!(history.state && history.state.__ttAuthSheet);
  authHistPushed = false;
  authHistUrl = '';
  if (fromBack || !wasOpen || !hadEntry) return;
  if (sameUrl && marker) {
    authPopFromClose = true;
    try { history.back(); } catch (_) { authPopFromClose = false; }
    /* popstate 가 오지 않는 예외에서도 다음 진짜 뒤로가기를 삼키지 않도록 잠시 뒤 풀어 둔다 */
    setTimeout(() => { authPopFromClose = false; }, 600);
  }
}
/* v185 — popstate 처리: ① closeAuth 가 부른 history.back() 이면 화면을 그대로 둔다
   ② 시트가 열려 있으면 시트만 먼저 닫고 뒤 화면을 바꾸지 않는다 ③ 아니면 false(평소 화면 전환) */
export function handleAuthPopstate() {
  if (authPopFromClose) { authPopFromClose = false; return true; }
  if (!A.open) return false;
  const keep = authHistUrl;
  closeAuth(true);
  if (keep && location.href !== keep) { try { history.pushState(null, '', keep); } catch (_) {} }
  return true;
}

/* ---------- 4) 처음 안내(튜토리얼) ---------- */
let tutIdx = 0;
export function openTutorial(ctx) {
  ctxRef = ctx || ctxRef;
  tutIdx = 0;
  const el = document.getElementById('tutorial');
  if (!el) return;
  el.hidden = false;
  paintTutorial();
  setTimeout(() => { try { const f = el.querySelector('#tutNext'); if (f) f.focus({ preventScroll: true }); } catch (_) {} }, 40);
  try { window.__ttokttokTutorial161 = { open: true }; } catch (_) {}
}
function closeTutorial() {
  const el = document.getElementById('tutorial');
  if (el) el.hidden = true;
  if (ctxRef && ctxRef.state) { ctxRef.state.tutorialSeen = true; ctxRef.save(); }
  try { window.__ttokttokTutorial161 = { open: false }; } catch (_) {}
}
function paintTutorial() {
  const el = document.getElementById('tutorial');
  if (!el) return;
  const s = TUTORIAL_STEPS[tutIdx] || TUTORIAL_STEPS[0];
  const step = el.querySelector('#tutStep'); if (step) step.textContent = `${tutIdx + 1} / ${TUTORIAL_STEPS.length}`;
  const ic = el.querySelector('#tutIco'); if (ic) ic.innerHTML = icon(s.icon, { size: 30, stroke: 2 });
  const t = el.querySelector('#tutTitle'); if (t) t.textContent = s.title;
  const b = el.querySelector('#tutBody'); if (b) b.textContent = s.body;
  const dots = el.querySelector('#tutDots');
  if (dots) dots.innerHTML = TUTORIAL_STEPS.map((x, i) => `<i class="${i === tutIdx ? 'on' : ''}"></i>`).join('');
  const nx = el.querySelector('#tutNext'); if (nx) nx.textContent = tutIdx >= TUTORIAL_STEPS.length - 1 ? '시작하기' : '다음';
  const tab = el.querySelector('#tutTab'); if (tab) tab.textContent = s.tab;
  const closeBtn = el.querySelector('#tutClose'); if (closeBtn && !closeBtn.innerHTML.trim()) closeBtn.innerHTML = icon('x', { size: 22, stroke: 2 });
}

/* ---------- 5) 이벤트 바인딩 (한 번만) ---------- */
export function initGate(ctx) {
  ctxRef = ctx;
  if (gateBound) return;
  gateBound = true;

  const gate = document.getElementById('entryGate');
  if (gate) {
    /* v218 — 게이트 모달 포커스 트랩: Tab 이 뒤 앱으로 빠지지 않는다 */
    gate.addEventListener('keydown', (e) => {
      if (e.key !== 'Tab') return;
      const f = Array.from(gate.querySelectorAll('button, a[href]')).filter((x) => !x.disabled && x.getAttribute('aria-hidden') !== 'true');
      if (!f.length) return;
      const i = f.indexOf(document.activeElement);
      if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
      else if (!e.shiftKey && (i === -1 || i === f.length - 1)) { e.preventDefault(); f[0].focus(); }
    });
    gate.addEventListener('click', (e) => {
      const b = e.target.closest('[data-gate]');
      if (!b) return;
      const a = b.dataset.gate;
      /* v184 — 둘러보기로 게이트를 닫을 때 보던 딥링크(상세 등)를 홈으로 버리지 않는다 */
      if (a === 'browse') { hideGate(true); if (ctxRef) ctxRef.rerender(); return; }
      if (a === 'book') { hideGate(true); if (ctxRef) ctxRef.bookOrConsult('eval'); return; }
      if (a === 'find') { hideGate(true); if (ctxRef) ctxRef.go('find'); return; }
      if (a === 'my') { hideGate(true); if (ctxRef) ctxRef.go(ctxRef.user().loggedIn ? 'my' : 'my'); if (!ctxRef.user().loggedIn) openAuth(ctxRef, { intent: 'login' }); return; }
      if (a === 'consult') { hideGate(true); if (ctxRef) ctxRef.go('consult'); return; }
      if (a === 'login') { openAuth(ctxRef, { intent: 'login' }); return; }
      if (a === 'phone') { openAuth(ctxRef, { intent: 'login', mode: 'phone' }); return; }
      if (a === 'kakao') { openAuth(ctxRef, { intent: 'login' }); setTimeout(() => { const k = document.getElementById('authKakao'); if (k) k.click(); }, 30); return; }
      if (a === 'teacherLogin') { openAuth(ctxRef, { intent: 'teacher' }); return; }
      /* v242 — 선생님 지원도 본 앱(390px) 안으로: ops.html 대신 #/apply 화면 */
      if (a === 'teacherApply') { hideGate(true); if (ctxRef) ctxRef.go('apply'); return; }
      if (a === 'terms') { hideGate(true); if (ctxRef) { setTimeout(() => { try { ctxRef.sheets.openTerms(ctxRef); } catch (_) {} }, 60); } return; }
      if (a === 'biz') { hideGate(true); if (ctxRef) { setTimeout(() => { try { ctxRef.sheets.openBiz(ctxRef); } catch (_) {} }, 60); } return; }
    });
  }
  const auth = document.getElementById('authSheet');
  if (auth) {
    auth.addEventListener('click', (e) => {
      if (e.target === auth) { closeAuth(); return; }
      if (e.target.closest('#authCloseText')) { closeAuth(); return; }
      if (e.target.closest('#authBack')) {
        if (A.mode === 'phone' && A.step > 1) { A.step -= 1; A.err = ''; renderAuth(); }
        else if (A.mode === 'phone' && A.step === 1) { A.mode = A.kakao ? '' : ''; A.err = ''; renderAuth(); }
        else if (A.mode === 'kakao-role') { A.kakao = null; A.mode = ''; renderAuth(); }
        else closeAuth();
      }
    });
  }
  const tut = document.getElementById('tutorial');
  if (tut) {
    tut.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') { closeTutorial(); e.preventDefault(); return; }
      if (e.key !== 'Tab') return;
      const f = Array.from(tut.querySelectorAll('button')).filter((x) => !x.disabled);
      if (!f.length) return;
      const i = f.indexOf(document.activeElement);
      if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
      else if (!e.shiftKey && (i === -1 || i === f.length - 1)) { e.preventDefault(); f[0].focus(); }
    });
    tut.addEventListener('click', (e) => {
      if (e.target === tut || e.target.closest('#tutClose') || e.target.closest('#tutSkip')) { closeTutorial(); return; }
      if (e.target.closest('#tutNext')) {
        if (tutIdx >= TUTORIAL_STEPS.length - 1) { closeTutorial(); return; }
        tutIdx += 1; paintTutorial();
      }
    });
  }
  window.addEventListener('pageshow', (ev) => {
    if (ev && ev.persisted) { A.busy = false; }
  });
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') A.busy = false; });
}

export function authState() { return { open: A.open, mode: A.mode, step: A.step, intent: A.intent, purpose: A.purpose, kakao: A.kakao ? { id: A.kakao.id, nickname: A.kakao.nickname } : null, phone: A.phone, role: A.role }; }
export function openAuthFor(ctx, opts) { return openAuth(ctx, opts); }

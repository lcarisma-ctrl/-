// 똑똑쌤 v3 — 휴대폰 문자 인증(OTP) 세션 · 카카오 로그인 연결 · 저장된 계정·동의 기록.
// v158과 같은 저장 키를 써서 선생님·관리자 앱(ops.html)과 로그인이 이어진다.
import { api } from './api.js';

export const AUTH_KEY = 'ttokttok_auth_session_v1';
export const SIGNUP_KEY = 'ttokttok_signup_v1';
export const LOCAL_USERS_KEY = 'ttokttok_local_users_v1';
// v158 선생님·관리자 앱(ops.html)과 같은 관리자 세션 키 — OTP 응답의 admin_token 을 저장하면 ops.html이 관리자로 인식한다.
export const ADMIN_KEY = 'ttokttok_admin_session_v1';
const TRUST_SEC = 30 * 24 * 3600;

export const digits = (v) => String(v == null ? '' : v).replace(/[^0-9]/g, '');

export function normPhone(v) {
  let d = digits(v);
  if (d.indexOf('82') === 0 && d.charAt(2) === '1') d = '0' + d.slice(2);
  else if (d.indexOf('82') === 0 && d.charAt(2) === '0') d = '0' + d.slice(4);
  if (d.charAt(0) !== '0' && d.length === 10) d = '0' + d;
  return d;
}

export function fmtPhone(v) {
  const d = digits(v).slice(0, 11);
  if (d.length > 7) return `${d.slice(0, 3)}-${d.slice(3, 7)}-${d.slice(7)}`;
  if (d.length > 3) return `${d.slice(0, 3)}-${d.slice(3)}`;
  return d;
}

export const maskPhone = (p) => {
  const d = digits(p);
  if (d.length < 7) return d ? '••••' : '';
  return `${d.slice(0, 3)}-••••-${d.slice(-4)}`;
};

function nowSec() { return Math.floor(Date.now() / 1000); }

function hashPhone(phone) {
  let h = 5381;
  const d = digits(phone);
  for (let i = 0; i < d.length; i += 1) h = ((h * 33) ^ d.charCodeAt(i)) >>> 0;
  return h.toString(36);
}

export function readSession() {
  try {
    const raw = localStorage.getItem(AUTH_KEY);
    if (!raw) return null;
    const s = JSON.parse(raw);
    return (s && (s.token || s.access_token)) ? s : null;
  } catch (_) { return null; }
}

export function usableSession(s) {
  if (!s || !(s.token || s.access_token)) return false;
  const until = Number(s.trust_until || 0);
  return until ? until > nowSec() : !!s.access_token;
}

function writeSession(s) { try { localStorage.setItem(AUTH_KEY, JSON.stringify(s)); } catch (_) {} }

export function currentSession() {
  const s = readSession();
  return usableSession(s) ? s : null;
}

export function sessionPhone() {
  const s = currentSession();
  return s ? normPhone(s.phone || '') : '';
}

export function sessionToken() {
  const s = currentSession();
  return s ? String(s.token || s.access_token || '') : '';
}

export function readSignup() {
  try {
    const v = JSON.parse(localStorage.getItem(SIGNUP_KEY) || 'null');
    return v && v.phone ? v : null;
  } catch (_) { return null; }
}

export function saveSignup(phone, name) {
  try {
    localStorage.setItem(SIGNUP_KEY, JSON.stringify({ phone: normPhone(phone), role: 'customer', name: name || '', at: new Date().toISOString() }));
  } catch (_) {}
}

export function clearSignup() { try { localStorage.removeItem(SIGNUP_KEY); } catch (_) {} }

export function requestOtp(phone) {
  return api.otpSend(normPhone(phone));
}

export function verifyOtp(phone, code) {
  const p = normPhone(phone);
  return api.otpVerify(p, code).then((d) => {
    if (!d || d.ok === false || !d.verified) {
      const err = new Error((d && d.error) || 'verify_failed');
      err.code = (d && d.error) || 'verify_failed';
      throw err;
    }
    const s = {
      token: String(d.token || ''),
      provider: 'otp',
      phone: p,
      user: { id: `usr_otp_${hashPhone(p)}`, phone: p },
      token_expires_at: nowSec() + Number(d.expires_in || 1800),
      trust_until: nowSec() + TRUST_SEC,
      saved_at: new Date().toISOString(),
      admin: d.admin === true,
      role: String(d.role || 'user'),
    };
    if (d.admin === true && d.admin_token) {
      s.admin_token = String(d.admin_token);
      try {
        localStorage.setItem(ADMIN_KEY, JSON.stringify({
          token: String(d.admin_token), phone: p,
          saved_at: new Date().toISOString(), trust_until: nowSec() + TRUST_SEC,
        }));
      } catch (_) {}
    }
    if (!s.token) { const e = new Error('verify_failed'); e.code = 'verify_failed'; throw e; }
    writeSession(s);
    return s;
  });
}

export function logout() {
  try { localStorage.removeItem(AUTH_KEY); } catch (_) {}
  /* v170 — 로그아웃 뒤 '카카오 로그인됨'·관리자 세션이 남지 않게 함께 정리한다 */
  try { localStorage.removeItem(ADMIN_KEY); } catch (_) {}
  try { localStorage.removeItem(KAKAO_KEY); } catch (_) {}
  clearSignup();
}

/* ---------- v161 · 저장된 계정 카드(A5) · 카카오 연결(A4) · 동의 기록(A3) ---------- */
export const SAVED_ACCOUNTS_KEY = 'ttokttok_saved_accounts_v1';
export const KAKAO_KEY = 'ttokttok_kakao_v1';
export const KAKAO_INTENT_KEY = 'ttokttok_kakao_intent';
export const KAKAO_CFG = {
  key: 'd1425671c21567acb70343849b59d492',   /* JavaScript 키(공개·도메인 제한) — v158 과 같은 값 */
  sdk: 'https://t1.kakaocdn.net/kakao_js_sdk/2.7.4/kakao.min.js',
};

export function readSavedAccounts() {
  try {
    const a = JSON.parse(localStorage.getItem(SAVED_ACCOUNTS_KEY) || '[]');
    return Array.isArray(a) ? a.filter((x) => x && x.phone).slice(0, 5) : [];
  } catch (_) { return []; }
}
export function upsertSavedAccount(phone, name, role) {
  const p = normPhone(phone || '');
  if (!p) return;
  const list = readSavedAccounts().filter((x) => normPhone(x.phone) !== p);
  list.unshift({ phone: p, name: String(name || '').slice(0, 20), role: String(role || 'customer'), at: new Date().toISOString() });
  try { localStorage.setItem(SAVED_ACCOUNTS_KEY, JSON.stringify(list.slice(0, 5))); } catch (_) {}
}
export function removeSavedAccount(phone) {
  const p = normPhone(phone || '');
  try { localStorage.setItem(SAVED_ACCOUNTS_KEY, JSON.stringify(readSavedAccounts().filter((x) => normPhone(x.phone) !== p))); } catch (_) {}
}

export function readKakao() {
  try { const k = JSON.parse(localStorage.getItem(KAKAO_KEY) || 'null'); return (k && k.id) ? k : null; } catch (_) { return null; }
}
export function saveKakao(link) {
  try {
    if (link) localStorage.setItem(KAKAO_KEY, JSON.stringify(link));
    else localStorage.removeItem(KAKAO_KEY);
  } catch (_) {}
}
export function kakaoRedirectUri() { return location.origin + location.pathname; }
export function kakaoIntentSet(v) { try { sessionStorage.setItem(KAKAO_INTENT_KEY, v || 'login'); } catch (_) {} }
export function kakaoIntentTake() {
  let v = 'login';
  try { v = sessionStorage.getItem(KAKAO_INTENT_KEY) || 'login'; sessionStorage.removeItem(KAKAO_INTENT_KEY); } catch (_) {}
  return v === 'teacher' ? 'teacher' : (v === 'signup' ? 'signup' : 'login');
}
/* 카카오 JS SDK 2.7 — 팝업 로그인 없이 인가코드 리다이렉트만 쓴다. */
let _kakaoLoading = null;
export function loadKakaoSdk() {
  if (typeof window !== 'undefined' && window.Kakao && window.Kakao.init) return Promise.resolve(true);
  if (_kakaoLoading) return _kakaoLoading;
  _kakaoLoading = new Promise((resolve) => {
    let done = false;
    const finish = (ok) => { if (done) return; done = true; _kakaoLoading = null; resolve(!!ok); };
    try {
      const old = document.getElementById('kakaoSdk161');
      if (old) { old.addEventListener('load', () => finish(true)); old.addEventListener('error', () => finish(false)); return; }
      const sc = document.createElement('script');
      sc.id = 'kakaoSdk161';
      sc.src = KAKAO_CFG.sdk;
      sc.addEventListener('load', () => finish(true));
      sc.addEventListener('error', () => finish(false));
      (document.head || document.body).appendChild(sc);
      setTimeout(() => finish(false), 8000);
    } catch (_) { finish(false); }
  });
  return _kakaoLoading;
}
export function startKakaoAuthorize(intent) {
  kakaoIntentSet(intent || 'login');
  return loadKakaoSdk().then((ok) => {
    if (!ok || !window.Kakao || !window.Kakao.init) return { ok: false, error: 'sdk_unavailable' };
    try {
      if (!window.Kakao.isInitialized || !window.Kakao.isInitialized()) window.Kakao.init(KAKAO_CFG.key);
      window.Kakao.Auth.authorize({ redirectUri: kakaoRedirectUri(), scope: 'profile_nickname' });
      return { ok: true, redirectUri: kakaoRedirectUri() };
    } catch (_) { return { ok: false, error: 'authorize_failed' }; }
  });
}
/* 돌아온 ?code= 를 국내 서버(/api/kakao/token)에서 토큰 교환·프로필 조회로 바꾼다.
   v166 — 서버가 HMAC 서명한 단기 kakao proof(24시간)도 함께 받아 연결·세션 확인에 쓴다. */
export function exchangeKakaoCode(code) {
  return api.kakaoToken(code, kakaoRedirectUri()).then((d) => {
    if (!d || d.ok !== true || !d.id) { const e = new Error('kakao_failed'); e.code = (d && d.error) || 'kakao_failed'; throw e; }
    return { id: String(d.id), nickname: String(d.nickname || ''), proof: String(d.proof || '') };
  });
}

/* v166 — 카카오만 누르고 아직 휴대폰 번호가 연결되지 않은 상태(게스트와 구분) */
export function kakaoGuest() {
  if (currentSession()) return null;
  const k = readKakao();
  if (!k || !k.id) return null;
  if (k.linked && k.phone) return null;
  return k;
}
/* 서버가 확인한 kakao 세션(OTP 검증 응답과 같은 모양)을 이 기기 로그인 세션으로 저장한다. */
export function writeKakaoSession(d, profile) {
  if (!d || d.ok !== true || d.linked !== true || !d.token) return null;
  const p = normPhone(d.phone || '');
  if (!p) return null;
  const role = String(d.role || 'user');
  const signupRole = role === 'teacher' || role === 'therapist' || role === 'partner' ? 'therapist' : 'customer';
  const s = {
    token: String(d.token || ''),
    provider: 'kakao',
    phone: p,
    user: { id: `usr_otp_${hashPhone(p)}`, phone: p },
    token_expires_at: nowSec() + Number(d.expires_in || 1800),
    trust_until: nowSec() + TRUST_SEC,
    saved_at: new Date().toISOString(),
    admin: d.admin === true,
    role,
  };
  if (d.admin === true && d.admin_token) {
    s.admin_token = String(d.admin_token);
    try {
      localStorage.setItem(ADMIN_KEY, JSON.stringify({
        token: String(d.admin_token), phone: p,
        saved_at: new Date().toISOString(), trust_until: nowSec() + TRUST_SEC,
      }));
    } catch (_) {}
  }
  writeSession(s);
  const nickname = String((profile && profile.nickname) || d.nickname || '').slice(0, 20);
  if (profile && profile.id) {
    saveKakao({ id: String(profile.id), nickname, phone: p, role: signupRole, linked: true, linkedAt: new Date().toISOString() });
  }
  try {
    localStorage.setItem(SIGNUP_KEY, JSON.stringify({ phone: p, role: signupRole, name: nickname || '회원', at: new Date().toISOString() }));
  } catch (_) {}
  upsertSavedAccount(p, nickname || '회원', signupRole);
  return s;
}
/* OTP 인증을 통과한 번호에 보관 중인 kakao proof 를 서버로 보내 영속 연결한다(실패해도 조용히 넘어감). */
export function linkKakaoPending(token, phone) {
  const k = readKakao();
  if (!k || !k.id || !k.proof || !token) return Promise.resolve(null);
  return api.kakaoLink(k.proof, token).then((d) => {
    if (!d || d.ok !== true || d.linked !== true) return null;
    const p = normPhone(phone || '');
    const next = {
      id: k.id, nickname: k.nickname || '', phone: p || '', role: k.role || 'customer',
      linked: true, linkedAt: d.linkedAt || new Date().toISOString(),
    };
    saveKakao(next);
    return next;
  }).catch(() => null);
}

/* 가입 동의 기록 — 이용약관·개인정보(필수), 광고성 정보(선택)를 시각·버전과 함께 남긴다. */
export function appendConsent(state, kind, extra) {
  if (!state) return null;
  const now = new Date().toISOString();
  const row = Object.assign({ id: `cs-${Date.now()}`, kind, at: now, termsVersion: 'v1', privacyVersion: 'v1.2' }, extra || {});
  const list = Array.isArray(state.consents) ? state.consents : (state.consents = []);
  list.unshift(row);
  state.consents = list.slice(0, 30);
  return row;
}

/* 이 기기의 똑똑쌤 저장 키만 지운다 — 서버 기록은 회원 탈퇴(/api/account/delete)로만 지운다. */
export function wipeDeviceStorage() {
  const removed = [];
  /* v182 — 글자 크기 설정은 기록이 아니라 화면 보기 설정이라 '기기 기록 지우기'로 초기화하지 않는다 */
  const KEEP = ['ttokttok.fontScale', 'ttokttok_textsize_v1'];
  try {
    const keys = [];
    for (let i = 0; i < localStorage.length; i += 1) { const k = localStorage.key(i); if (k && k.indexOf('ttokttok') === 0 && KEEP.indexOf(k) === -1) keys.push(k); }
    keys.forEach((k) => { try { localStorage.removeItem(k); removed.push(k); } catch (_) {} });
  } catch (_) {}
  try {
    const keys = [];
    for (let i = 0; i < sessionStorage.length; i += 1) { const k = sessionStorage.key(i); if (k && k.indexOf('ttokttok') === 0) keys.push(k); }
    keys.forEach((k) => { try { sessionStorage.removeItem(k); } catch (_) {} });
  } catch (_) {}
  return removed;
}

/* 관리자(대표) 세션 — ops.html TT_ADMIN 과 같은 키·같은 모양 */
export function adminSession() {
  try {
    const s = JSON.parse(localStorage.getItem(ADMIN_KEY) || 'null');
    if (!s || !s.token) return null;
    if (Number(s.trust_until || 0) && Number(s.trust_until) <= nowSec()) return null;
    return s;
  } catch (_) { return null; }
}
export function isAdmin() {
  const s = currentSession();
  if (s && s.admin === true) return true;
  return !!adminSession();
}

/* 로그인 직후 계정 역할 분기 — v158 과 같은 기준(관리자 토큰 · 선생님 가입기록 · 선생님 프로필)으로
   customer / teacher / admin 을 정한다. */
export function accountRole(phone, sess) {
  const p = normPhone(phone || '');
  const s = sess || currentSession();
  const r = String((s && s.role) || '').toLowerCase();
  if ((s && s.admin === true) || r === 'admin' || (s && s.admin_token)) return 'admin';
  const as = adminSession();
  if (as && p && normPhone(as.phone || '') === p) return 'admin';
  if (r === 'teacher' || r === 'therapist' || r === 'partner') return 'teacher';
  const sg = readSignup();
  if (sg && sg.role === 'therapist' && p && normPhone(sg.phone || '') === p) return 'teacher';
  try {
    const pt = JSON.parse(localStorage.getItem('ttokttok_partner_v1') || 'null');
    if (pt && p && normPhone(pt.phone || '') === p && /^(approved|active|verified)$/.test(String(pt.status || pt.activity || ''))) return 'teacher';
  } catch (_) {}
  return 'customer';
}

/* 인증 오류 → 사용자 문구 (v158 기준) */
export function otpErrorText(err, stage) {
  const code = String((err && err.code) || '');
  const kind = code === 'too_soon' || code === 'rate' || code === 'rate_limited' || code === 'phone_daily_limit' || code === 'daily_cap_reached' ? 'rate'
    : code === 'invalid_phone' || code === 'phone' ? 'phone'
      : code === 'code_mismatch' ? 'invalid'
        : code === 'code_expired' || code === 'no_code' ? 'expired'
          : code === 'too_many_attempts' ? 'locked'
            : (code === 'network' || code === 'timeout') ? 'network' : 'server';
  if (kind === 'rate') return '문자를 너무 자주 보냈어요. 잠시 뒤에 다시 시도해 주세요.';
  if (kind === 'phone') return '이 번호로는 문자를 보낼 수 없어요. 번호를 다시 확인해 주세요.';
  if (kind === 'invalid') {
    const left = err && err.attemptsLeft;
    return '인증번호가 맞지 않아요. 문자를 다시 확인해 주세요.' + (left != null && left >= 0 ? ` (남은 시도 ${left}회)` : '');
  }
  if (kind === 'expired') return '인증번호가 만료됐어요. 다시 받기를 눌러 주세요.';
  if (kind === 'locked') return '인증번호를 여러 번 틀렸어요. 잠시 뒤에 인증번호를 다시 받아 주세요.';
  if (kind === 'network') return '인터넷 연결을 확인하고 다시 시도해 주세요.';
  if (stage === 'send') return '지금은 문자를 보내지 못했어요. 잠시 뒤 다시 시도하시거나 카카오 채널로 문의해 주세요.';
  return '인증을 마치지 못했어요. 잠시 뒤에 다시 시도해 주세요.';
}

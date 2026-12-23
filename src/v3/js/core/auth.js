// 똑똑쌤 v3 — 휴대폰 문자 인증(OTP) 세션. v158과 같은 저장 키를 써서 선생님·관리자 앱(ops.html)과 로그인이 이어진다.
import { api } from './api.js';

export const AUTH_KEY = 'ttokttok_auth_session_v1';
export const SIGNUP_KEY = 'ttokttok_signup_v1';
export const LOCAL_USERS_KEY = 'ttokttok_local_users_v1';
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
    };
    if (!s.token) { const e = new Error('verify_failed'); e.code = 'verify_failed'; throw e; }
    writeSession(s);
    return s;
  });
}

export function logout() {
  try { localStorage.removeItem(AUTH_KEY); } catch (_) {}
  clearSignup();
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

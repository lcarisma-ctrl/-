// 똑똑쌤 v3 — 국내 중계 서버(relay v2.7) 연동
//   · 문자 인증(/api/otp/*) · 예약·문의 저장(/api/intake/*) · 토스 결제 주문/승인(/api/pay/*)
//   · v2.7 커뮤니티 API: 채팅(/api/chat/messages) · 기록(/api/records) · 후기(/api/reviews) · 포인트(/api/points)
//   · 카카오 로그인 토큰 교환(/api/kakao/token — nginx → kakao-auth 8123)
//   · 실제 승인·문자 발송은 서버(49.247.132.133)에서만 일어난다. 비밀 키는 앱에 넣지 않는다.
export const API_BASE = 'https://49-247-132-133.sslip.io';

function mkError(code, status, extra) {
  const e = new Error(code || 'network');
  e.code = code || 'network';
  if (status) e.status = status;
  if (extra) Object.assign(e, extra);
  return e;
}

/* 로그인 세션(OTP)과 관리자 세션에서 인증 헤더를 만든다 — 서버는 X-Admin-Token 을 X-User-Token 보다 먼저 본다. */
export function authHeaders() {
  const h = {};
  try {
    const a = JSON.parse(localStorage.getItem('ttokttok_admin_session_v1') || 'null');
    if (a && a.token && (!Number(a.trust_until || 0) || Number(a.trust_until) > Math.floor(Date.now() / 1000))) h['X-Admin-Token'] = String(a.token);
  } catch (_) {}
  try {
    const s = JSON.parse(localStorage.getItem('ttokttok_auth_session_v1') || 'null');
    if (s && (s.token || s.access_token)) {
      h['X-User-Token'] = String(s.token || s.access_token);
      if (s.phone) h['X-User-Phone'] = String(s.phone).replace(/[^0-9]/g, '');
    }
  } catch (_) {}
  return h;
}

function parseResponse(res, txt) {
  let d = null;
  try { d = txt ? JSON.parse(txt) : null; } catch (_) { d = null; }
  d = (d && typeof d === 'object') ? d : {};
  if (!res.ok || d.ok === false) {
    const code = String(d.error || d.code || ('http_' + res.status));
    throw mkError(code, res.status, {
      attemptsLeft: d.attempts_left != null ? Number(d.attempts_left) : null,
      retryAfter: d.retry_after != null ? Number(d.retry_after) : null,
      serverMessage: String(d.message || ''),
      body: d,
    });
  }
  return d;
}

export function apiPost(path, body, opts = {}) {
  const ms = opts.timeout || 15000;
  const ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
  const timer = setTimeout(() => { try { if (ctrl) ctrl.abort(); } catch (_) {} }, ms);
  const headers = Object.assign({ 'Content-Type': 'application/json' }, opts.headers || {}, opts.auth ? authHeaders() : {});
  return fetch(API_BASE + path, {
    method: 'POST',
    headers,
    body: JSON.stringify(body || {}),
    cache: 'no-store',
    signal: ctrl ? ctrl.signal : undefined,
  }).then((res) => res.text().then((txt) => {
    clearTimeout(timer);
    return parseResponse(res, txt);
  })).catch((err) => {
    clearTimeout(timer);
    if (err && err.code && err.code !== 'network') throw err;
    if (err && err.name === 'AbortError') throw mkError('timeout');
    throw mkError('network');
  });
}

export function apiGet(path, params, opts = {}) {
  const ms = opts.timeout || 15000;
  const ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
  const timer = setTimeout(() => { try { if (ctrl) ctrl.abort(); } catch (_) {} }, ms);
  const qs = Object.keys(params || {}).filter((k) => params[k] !== undefined && params[k] !== null && params[k] !== '')
    .map((k) => `${encodeURIComponent(k)}=${encodeURIComponent(params[k])}`).join('&');
  const headers = Object.assign({}, opts.headers || {}, opts.auth === false ? {} : authHeaders());
  return fetch(API_BASE + path + (qs ? `?${qs}` : ''), {
    method: 'GET', headers, cache: 'no-store', signal: ctrl ? ctrl.signal : undefined,
  }).then((res) => res.text().then((txt) => {
    clearTimeout(timer);
    return parseResponse(res, txt);
  })).catch((err) => {
    clearTimeout(timer);
    if (err && err.code && err.code !== 'network') throw err;
    if (err && err.name === 'AbortError') throw mkError('timeout');
    throw mkError('network');
  });
}

export const api = {
  otpSend(phone) { return apiPost('/api/otp/send', { phone }); },
  otpVerify(phone, code) { return apiPost('/api/otp/verify', { phone, code: String(code == null ? '' : code) }); },
  intakeBooking(payload) { return apiPost('/api/intake/booking', payload); },
  /* v242 — 선생님 지원서를 본 앱(390px) 안에서 접수한다(ops.html 로 넘어가지 않는다) */
  intakeTeacher(payload) { return apiPost('/api/intake/teacher', payload); },
  intakeMine(token, phone) { return apiPost('/api/intake/mine', { phone, token }); },
  intakeChange(token, phone, id, action, opts) {
    return apiPost('/api/intake/change', Object.assign({ phone, token, id, action }, opts || {}));
  },
  evalCheck(phone) { return apiPost('/api/intake/eval-check', { phone }); },
  accountDelete(payload) { return apiPost('/api/account/delete', payload || {}, { timeout: 20000 }); },
  payOrder(payload) { return apiPost('/api/pay/order', payload, { timeout: 15000 }); },
  payConfirm(payload) { return apiPost('/api/pay/confirm', payload, { timeout: 25000 }); },
  /* v2.7 커뮤니티 API — 예약 확정된 방문의 1:1 채팅 · 선생님 기록 · 후기 · 포인트 */
  chatMessages(bookingId, opts) { return apiGet('/api/chat/messages', { bookingId }, opts); },
  chatSend(bookingId, text) { return apiPost('/api/chat/messages', { bookingId, text }, { auth: true }); },
  records(bookingId, opts) { return apiGet('/api/records', bookingId ? { bookingId } : {}, opts); },
  recordCreate(payload) { return apiPost('/api/records', payload, { auth: true }); },
  reviews(params, opts) { return apiGet('/api/reviews', params || {}, Object.assign({ auth: false }, opts || {})); },
  reviewCreate(payload) { return apiPost('/api/reviews', payload, { auth: true }); },
  points(opts) { return apiGet('/api/points', {}, opts); },
  /* 카카오 인가코드 → 토큰 교환(서버 kakao-auth 8123, nginx /api/kakao/) */
  kakaoToken(code, redirectUri) { return apiPost('/api/kakao/token', { code, redirect_uri: redirectUri }, { timeout: 12000 }); },
  /* v166 — 카카오 proof 검증 세션(연결된 번호면 OTP 없이 토큰 발급) · OTP 통과 번호에 kakao_id 연결 */
  kakaoSession(proof) { return apiPost('/api/kakao/session', { proof }, { timeout: 12000 }); },
  kakaoLink(proof, token) { return apiPost('/api/kakao/link', { proof, token }, { timeout: 12000 }); },
};

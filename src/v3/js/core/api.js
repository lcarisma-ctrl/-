// 똑똑쌤 v3 — 국내 중계 서버(relay v2.6) 연동
//   · 문자 인증(/api/otp/*) · 예약·문의 저장(/api/intake/*) · 토스 결제 주문/승인(/api/pay/*)
//   · 실제 승인·문자 발송은 서버(49.247.132.133)에서만 일어난다. 비밀 키는 앱에 넣지 않는다.
export const API_BASE = 'https://49-247-132-133.sslip.io';

function mkError(code, status, extra) {
  const e = new Error(code || 'network');
  e.code = code || 'network';
  if (status) e.status = status;
  if (extra) Object.assign(e, extra);
  return e;
}

export function apiPost(path, body, opts = {}) {
  const ms = opts.timeout || 15000;
  const ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
  const timer = setTimeout(() => { try { if (ctrl) ctrl.abort(); } catch (_) {} }, ms);
  const headers = Object.assign({ 'Content-Type': 'application/json' }, opts.headers || {});
  return fetch(API_BASE + path, {
    method: 'POST',
    headers,
    body: JSON.stringify(body || {}),
    cache: 'no-store',
    signal: ctrl ? ctrl.signal : undefined,
  }).then((res) => res.text().then((txt) => {
    clearTimeout(timer);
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
  intakeMine(token, phone) { return apiPost('/api/intake/mine', { phone, token }); },
  intakeChange(token, phone, id, action, opts) {
    return apiPost('/api/intake/change', Object.assign({ phone, token, id, action }, opts || {}));
  },
  evalCheck(phone) { return apiPost('/api/intake/eval-check', { phone }); },
  accountDelete(payload) { return apiPost('/api/account/delete', payload || {}, { timeout: 20000 }); },
  payOrder(payload) { return apiPost('/api/pay/order', payload, { timeout: 15000 }); },
  payConfirm(payload) { return apiPost('/api/pay/confirm', payload, { timeout: 25000 }); },
};

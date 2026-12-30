// 똑똑쌤 v3 — 토스페이먼츠 실결제 연동 (v158 실결제 설정 그대로)
//   · mode 'live' · 클라이언트 키 live_ck_… (API 개별 연동 키 · 공개 키만) · 서버(relay v2.6) /api/pay/order → /api/pay/confirm
//   · 허용 상품: p1(1회권 90,000원) · p10(10회권 900,000원) — 다른 이용권은 서버 가격표에 없다.
import { API_BASE, apiPost } from './api.js';

export const TT_PAY_CONFIG = {
  mode: 'live',
  apiBase: API_BASE,
  /* v236 — 토스 v2 payment().requestPayment() 는 API 개별 연동 키(live_ck_)만 받는다. 결제위젯 키(gck_)는 NOT_SUPPORTED_WIDGET_KEY 로 거부된다 */
  liveClientKey: 'live_ck_c19DqNcagO9aVe118PBMmin7USo4ISFbqa',
  testClientKey: 'test_gck_docs_Ovk5rk1EwkEbP0W43n07xlzm',
  allowedPasses: ['p1', 'p10'],
  cardReviewNotice: true,
};
export const TT_PAY_BANK_NOTICE = '현대카드는 카드사 심사 중으로, 현재 국민·하나·BC·신한·삼성·롯데·농협·우리카드, 계좌이체, 간편결제(카카오·토스·네이버페이)로 결제하실 수 있어요.';

export function payIsLive() {
  try { return String(TT_PAY_CONFIG.mode || 'test').toLowerCase() === 'live'; } catch (_) { return false; }
}
export function payNoticeOn() { return payIsLive() && TT_PAY_CONFIG.cardReviewNotice === true; }
export function payAllowedPass(id) {
  return !payIsLive() || String(id) === 'eval' || TT_PAY_CONFIG.allowedPasses.indexOf(String(id)) !== -1;
}

export function payErrorText(err) {
  const c = String((err && err.code) || '');
  const s = Number(err && err.status) || 0;
  if (c === 'confirm_timeout' || c === 'toss_timeout' || c === 'timeout' || s === 504) return '결제가 아직 확인되지 않았어요. 잠시 뒤 다시 시도해 주세요. 주문번호는 그대로예요.';
  if (c === 'amount_mismatch') return '결제 금액을 확인하지 못해 확정하지 않았어요.';
  if (c === 'network' || c === 'order_timeout') return '결제 서버에 연결하지 못했어요. 인터넷 연결을 확인해 주세요.';
  if (c === 'confirm_in_progress') return '결제 승인을 확인하고 있어요. 잠시만 기다려 주세요.';
  if (c === 'pay_disabled' || c === 'pay_not_configured') return '지금은 카드 결제를 잠시 받지 않아요.';
  if (c === 'order_expired') return '주문이 만료됐어요. 다시 시도해 주세요.';
  if (c === 'order_already_used' || c === 'order_exists') return '이미 처리된 주문이에요. 예약 내역을 확인해 주세요.';
  if (c === 'toss_error') return '카드 결제가 완료되지 않았어요. 금액은 청구되지 않았어요.';
  if (c === 'ip_rate_limited') return '결제 요청이 잠시 많아요. 1분 뒤에 다시 시도해 주세요.';
  /* v173 — relay.py 가 돌려주는 나머지 오류 코드도 사용자 문구로 맞춘다 */
  if (c === 'not_payable') return '지금은 이 상품을 결제할 수 없어요. 상품을 다시 골라 주세요.';
  if (c === 'order_not_found') return '결제 주문을 찾지 못했어요. 처음부터 다시 시도해 주세요.';
  if (c === 'order_canceled') return '취소된 주문이에요. 다시 시도해 주세요.';
  if (c === 'order_not_pending') return '이미 처리된 주문이에요. 예약 내역을 확인해 주세요.';
  if (c === 'toss_invalid_response') return '결제 결과를 확인하지 못했어요. 잠시 뒤 예약 내역을 확인해 주세요.';
  if (c === 'invalid_phone') return '휴대폰 번호를 다시 확인해 주세요.';
  if (c === 'name_required') return '이름을 2자 이상 입력해 주세요.';
  if (c === 'origin_not_allowed' || c === 'forbidden' || c === 'http_403') return '지금 열린 주소에서는 결제를 보낼 수 없어요. 공식 앱 주소에서 다시 시도해 주세요.';
  if (c === 'bad_json' || c === 'bad_request') return '결제 정보를 확인하지 못했어요. 다시 시도해 주세요.';
  return '결제를 마치지 못했어요. 다시 시도해 주세요.';
}

export function tossPayErr(code) {
  const h = {
    NEED_CARD_PAYMENT_DETAIL: '카드사와 할부 개월(일시불 포함)을 모두 선택한 뒤 다시 눌러 주세요.',
    PAY_PROCESS_CANCELED: '결제를 취소했어요. 다시 시도할 수 있어요.',
    PAY_PROCESS_ABORTED: '결제가 중단됐어요. 다시 시도해 주세요.',
    REJECT_CARD_PAYMENT: '카드 결제가 거절됐어요. 다른 카드나 결제 수단을 골라 주세요.',
    EXCEED_MAX_CARD_INSTALLMENT_PLAN: '선택한 할부 개월을 사용할 수 없어요. 할부 개월을 바꿔 주세요.',
    INVALID_STOPPED_CARD: '정지된 카드예요. 다른 카드로 결제해 주세요.',
    EXCEED_MAX_DAILY_PAYMENT_COUNT: '하루 결제 한도를 넘었어요. 내일 다시 시도해 주세요.',
    NOT_SUPPORTED_INSTALLMENT_PLAN_CARD_OR_MERCHANT: '이 카드는 할부를 사용할 수 없어요. 일시불로 결제해 주세요.',
  };
  return h[code] || '결제가 끝나지 않았어요. 다시 시도해 주세요.';
}

export function tossKey() {
  let k = '';
  try { k = new URLSearchParams(location.search).get('tosskey') || ''; } catch (_) {}
  /* v236 — API 개별 연동 키만 허용(test_ck_ / live_ck_). 결제위젯 키(_gck_)는 걸러 낸다 */
  if (payIsLive()) return /^test_ck_[A-Za-z0-9_=.\-]{6,120}$/.test(k) ? k : TT_PAY_CONFIG.liveClientKey;
  if (!/^(test|live)_ck_[A-Za-z0-9_=.\-]{6,120}$/.test(k)) k = TT_PAY_CONFIG.testClientKey;
  return k;
}

let sdkPromise = null;
export function tossLoad() {
  if (window.TossPayments) return Promise.resolve(window.TossPayments);
  if (sdkPromise) return sdkPromise;
  sdkPromise = new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = 'https://js.tosspayments.com/v2/standard';
    s.async = true;
    s.onload = () => { if (window.TossPayments) resolve(window.TossPayments); else reject(Object.assign(new Error('SDK_NOT_READY'), { code: 'SDK_NOT_READY' })); };
    s.onerror = () => reject(Object.assign(new Error('SDK_LOAD_FAILED'), { code: 'SDK_LOAD_FAILED' }));
    (document.head || document.documentElement).appendChild(s);
    setTimeout(() => { if (!window.TossPayments) reject(Object.assign(new Error('SDK_TIMEOUT'), { code: 'SDK_TIMEOUT' })); }, 9000);
  });
  return sdkPromise;
}

const inflight = {};
const doneOrders = {};

export const PAY = {
  createOrder(payload) {
    return apiPost('/api/pay/order', payload || {}, { timeout: 15000 }).then((d) => {
      if (!d || !d.orderId) { const e = new Error('network'); e.code = 'network'; throw e; }
      return d;
    });
  },
  confirm(p) {
    const k = String((p && p.paymentKey) || '');
    const oid = String((p && p.orderId) || '');
    const amt = Number(p && p.amount);
    if (!oid || k.length < 6 || k.length > 200 || !(amt > 0) || Math.floor(amt) !== amt) {
      const e = new Error('bad_request'); e.code = 'bad_request'; return Promise.reject(e);
    }
    const key = `${oid}|${k}|${amt}`;
    if (doneOrders[oid]) return doneOrders[oid].key === key ? Promise.resolve(doneOrders[oid].result) : Promise.reject(Object.assign(new Error('order_already_used'), { code: 'order_already_used' }));
    if (inflight[oid]) return inflight[oid].key === key ? inflight[oid].promise : Promise.reject(Object.assign(new Error('confirm_in_progress'), { code: 'confirm_in_progress' }));
    const pr = apiPost('/api/pay/confirm', { paymentKey: k, orderId: oid, amount: amt }, { timeout: 25000 }).then((d) => {
      if (!d || d.status !== 'DONE') { const e = new Error('toss_error'); e.code = 'toss_error'; throw e; }
      if (d.amount != null && Number(d.amount) !== amt) { const e = new Error('amount_mismatch'); e.code = 'amount_mismatch'; throw e; }
      doneOrders[oid] = { key, result: d };
      delete inflight[oid];
      return d;
    }).catch((err) => {
      delete inflight[oid];
      if (err && err.orderId == null) err.orderId = oid;
      throw err;
    });
    inflight[oid] = { key, promise: pr };
    return pr;
  },
  state() { return { base: API_BASE, inflight: Object.keys(inflight).length, done: Object.keys(doneOrders).length }; },
};

/* 결제창 열기 — 성공/실패 모두 현재 앱(app root)으로 ?payment=success|fail 로 돌아온다 */
export function requestTossPayment(req) {
  /* v236 — requestPayment() 는 method 가 필수다. 빠지면 INVALID_PARAMETERS 로 결제창이 열리지 않으므로 CARD 를 기본값으로 넣는다 */
  const safe = Object.assign({}, req || {});
  if (!safe.method) safe.method = 'CARD';
  return tossLoad().then((TP) => {
    const payment = TP(tossKey()).payment({ customerKey: TP.ANONYMOUS });
    return payment.requestPayment(safe);
  });
}

export function payBaseUrl() {
  return location.origin + location.pathname;
}

// 똑똑쌤 v3 — 실제 데이터 저장(localStorage) · 예약/이용권 모델
//   예약 상태값: none → requested → confirmed (선생님·관리자 앱과 같은 기준값)
import { digits, normPhone } from './auth.js';
import { CONSENT_ITEMS } from '../data.js';

export const V3_STATE_KEY = 'ttokttok_v3_state_v1';
export const PENDING_PAY_KEY = 'ttokttok_v3_pending_pay_v1';
export const CHAT_KEY = 'ttokttok_chat_v1';

export const pad2 = (n) => (n < 10 ? '0' : '') + n;

export function isoToday() {
  const d = new Date();
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
export function dateFromIso(iso) {
  const p = String(iso || '').split('-').map(Number);
  if (p.length !== 3 || !p[0]) return null;
  return new Date(p[0], p[1] - 1, p[2], 12, 0, 0, 0);
}
export function isoOfOffset(idx) {
  const d = new Date();
  d.setHours(12, 0, 0, 0);
  d.setDate(d.getDate() + Number(idx || 0));
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
export function offsetOfIso(iso) {
  const d = dateFromIso(iso);
  if (!d) return null;
  const t = new Date();
  t.setHours(12, 0, 0, 0);
  return Math.round((d.getTime() - t.getTime()) / 86400000);
}
export function expiryIso(fromIso, days = 90) {
  const d = dateFromIso(fromIso) || new Date();
  d.setDate(d.getDate() + days);
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
/* v212 — 포인트 유효기간: 적립일 + 12개월(말일 보정). 이용권(90일)과 날짜를 분리해 보여 준다 */
export function expiryMonthsIso(fromIso, months = 12) {
  const d = dateFromIso(fromIso) || new Date();
  const day = d.getDate();
  d.setDate(1);
  d.setMonth(d.getMonth() + months);
  const last = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();
  d.setDate(Math.min(day, last));
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
export function validityDates212() {
  const today = isoToday();
  const passIso = expiryIso(today, 90);
  const pointIso = expiryMonthsIso(today, 12);
  const fmt = (iso) => String(iso).replace(/-/g, '.');
  return { todayIso: today, passIso, pointIso, passLabel: fmt(passIso), pointLabel: fmt(pointIso) };
}

/* v213 — 다음 방문 단일 소스(SSOT): 같은 예약 원장(state.bookings · state.reservation) 하나에서 파생한다.
   · 요청·확정만 · 지난 날짜 제외 · 오늘은 예정 시각이 지나면(경과) 제외 */
export function resvTimePassed213(time, now) {
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(time || '').trim());
  if (!m) return false;
  const n = now instanceof Date ? now : new Date();
  return (n.getHours() * 60 + n.getMinutes()) > ((+m[1]) * 60 + (+m[2]));
}
export function upcomingVisits213(state) {
  const today = isoToday();
  const seen = new Set();
  const out = [];
  const add = (b) => {
    if (!b || !b.id || seen.has(b.id)) return;
    const st = String(b.status || '');
    if (st !== 'requested' && st !== 'confirmed') return;
    const iso = String(b.dateIso || '').slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(iso) || iso < today) return;
    if (iso === today && resvTimePassed213(b.time)) return;
    seen.add(b.id);
    out.push(b);
  };
  (state.bookings || []).forEach(add);
  if (state.reservation && state.reservation.id) add(state.reservation);
  out.sort((a, b) => `${a.dateIso || ''} ${a.time || ''}`.localeCompare(`${b.dateIso || ''} ${b.time || ''}`));
  return out;
}
export function nextVisit213(state) { return upcomingVisits213(state)[0] || null; }

/* v215 — 최소 Visit selector: 방문 원장(bookings · reservation) 하나에서 다음 방문·오늘 방문·알림을 함께 파생한다.
   홈 '다음 방문', 관리 '다가오는 방문', 알림함 '내 소식'이 서로 다른 계산을 하지 않도록 이 selector 하나를 쓴다. */
export function visitLedger215(state) {
  const st = state || {};
  const today = isoToday();
  const seen = new Set();
  const all = [];
  const add = (b) => {
    if (!b || !b.id || seen.has(b.id)) return;
    seen.add(b.id); all.push(b);
  };
  const list = Array.isArray(st.bookings) ? st.bookings : [];
  if (st.reservation && st.reservation.id) {
    const merged = Object.assign({}, st.reservation, list.find((b) => b && b.id === st.reservation.id) || {});
    add(merged);
  }
  list.forEach(add);
  const open = (b) => b && (b.status === 'requested' || b.status === 'confirmed');
  const upcoming = upcomingVisits213(st);
  const todayVisits = all.filter((b) => open(b) && String(b.dateIso || '').slice(0, 10) === today)
    .sort((a, b) => String(a.time || '').localeCompare(String(b.time || '')));
  return { today, all, next: upcoming[0] || null, upcoming, todayVisits };
}
export function todayVisits215(state) { return visitLedger215(state).todayVisits; }
/* 알림함 '내 소식' 파생 — 방문 알림은 모두 visitLedger215 의 next·todayVisits 에서만 만든다 */
export function visitNotifs215(state, prefs) {
  const p = prefs || {};
  const led = visitLedger215(state);
  const out = [];
  if (!led.next) return out;
  const fmt = (b) => `${String(b.dateIso || '').slice(5).replace('-', '.')} ${b.time || ''}`.trim();
  if (p.booking !== false) {
    const r = led.next;
    out.push(r.status === 'confirmed'
      ? { kind: 'visit', id: 'visit-next-' + r.id, icon: 'badge-check', title: '예약이 확정됐어요', sub: `${fmt(r)} · ${r.partnerId || ''}`, act: 'my', bookingId: r.id }
      : { kind: 'visit', id: 'visit-next-' + r.id, icon: 'calendar', title: '예약 요청을 보냈어요', sub: `${fmt(r)} · 선생님 확인 대기`, act: 'my', bookingId: r.id });
    led.todayVisits.filter((b) => b.id !== r.id).forEach((b) => {
      out.push({ kind: 'visit', id: 'visit-today-' + b.id, icon: 'calendar', title: '오늘 방문이 있어요', sub: `${b.time || ''} · ${b.partnerId || ''}`, act: 'records', bookingId: b.id });
    });
  }
  return out;
}

/* v165 — 방문 전 전자 동의서 필수 3항목(서비스·안전·개인정보) 동의 여부 */
export function requiredConsentOk(state) {
  const ag = state && state.consentSheet && state.consentSheet.agreed;
  if (!ag) return false;
  return CONSENT_ITEMS.filter((it) => it.required).every((it) => ag[it.key] === true);
}

/* 상품(화면 id) ↔ 결제 passId (relay PAY_PASSES: p1 90,000 / p10 900,000) */
export const PLAN_PASS = { eval: 'eval', once: 'p1', pack: 'p10' };
export const PASS_PLAN = { eval: 'eval', p1: 'once', p10: 'pack' };

export function genOrderId(existing) {
  const d = new Date();
  const head = `TT-${String(d.getFullYear()).slice(2)}${pad2(d.getMonth() + 1)}${pad2(d.getDate())}-`;
  const used = new Set((existing || []).map((b) => String(b && (b.orderId || b.id) || '')));
  for (let i = 0; i < 200; i += 1) {
    const oid = head + String(Math.floor(1000 + Math.random() * 9000));
    if (!used.has(oid)) return oid;
  }
  return head + String(Date.now()).slice(-5);
}

export function mapServerStatus(s) {
  return ({
    received: 'requested', contacted: 'requested', assigned: 'requested', rescheduled: 'requested',
    confirmed: 'confirmed', canceled: 'canceled', cancel: 'canceled',
    done: 'completed', completed: 'completed', no_show: 'noshow',
  })[String(s || '')] || '';
}

/* ---------- v3 상태 저장/복원 ---------- */
export function loadV3State() {
  try {
    const raw = localStorage.getItem(V3_STATE_KEY);
    if (!raw) return null;
    const o = JSON.parse(raw);
    return (o && typeof o === 'object') ? o : null;
  } catch (_) { return null; }
}

export function saveV3State(state) {
  try {
    const out = {
      v: 1,
      savedAt: new Date().toISOString(),
      favs: Array.from(state.favs || []),
      homeRegion: state.homeRegion,
      homeCond: state.homeCond || '전체',
      find: state.find,
      reservation: state.reservation,
      bookings: state.bookings || [],
      passes: state.passes || [],
      points: state.points || 0,
      evalUsed: !!state.evalUsed,
      chat: state.chat,
      tools: state.tools,
      consult: state.consult ? (() => { const c = JSON.parse(JSON.stringify(state.consult || {})); delete c._moreOpen209; return c; })() : state.consult,
      regionNotice: state.regionNotice || [],
      teacherNotice: state.teacherNotice || [],
      profile: state.profile || {},
      addresses: state.addresses || [],
      notifPrefs: state.notifPrefs || {},
      consents: state.consents || [],
      /* v161 — 서버 응답 캐시·기능 기억(오프라인일 때 마지막으로 받은 값만 정직하게 보여준다) */
      recordsCache: state.recordsCache || null,
      reviewsCache: state.reviewsCache || null,
      pointsLedger: state.pointsLedger || null,
      tutorialSeen: !!state.tutorialSeen,
      recentSearch: state.recentSearch || [],
      coupons: state.coupons || [],
      cards: state.cards || [],
      draft: state.draft || null,
      visitTrack: state.visitTrack || [],
      /* v175 — 관리 탭 세그먼트(일정 | 기록) */
      manageTab: state.manageTab === 'logs' ? 'logs' : 'schedule',
      /* v238 — 상태 필터 칩(일정 · 기록) */
      manageBkFilter: ['all', 'upcoming', 'done', 'canceled'].includes(state.manageBkFilter) ? state.manageBkFilter : 'all',
      manageLogFilter: ['all', 'journal', 'assessment', 'goal'].includes(state.manageLogFilter) ? state.manageLogFilter : 'all',
      /* v177 — 관리 > 일정 월간 달력에서 보던 달·고른 날짜 */
      manageCal: state.manageCal || '',
      manageCalDate: state.manageCalDate || '',
      /* v170 — 날짜별 몸 상태 기록(불편감 0~10 · 움직임 범위 · 메모)과 보고 있던 날짜 */
      selfLogs: state.selfLogs || {},
      recDate: state.recDate || '',
      consentSheet: state.consentSheet || null,
      bookmark: state.bookmark || null,
      callbacks: state.callbacks || [],
      /* v165 — 작성 중인 예약(상품·날짜·단계)을 새로고침·로그인 복귀 뒤에도 잃지 않게 저장 */
      booking: state.booking ? (() => { const b = JSON.parse(JSON.stringify(state.booking || {})); delete b._fromDraft; delete b._payBusy; return b; })() : null,
      /* v242 — 선생님 지원서 초안(본 앱 안 지원 화면) */
      apply: state.apply ? (() => { const a = JSON.parse(JSON.stringify(state.apply || {})); delete a.busy; return a; })() : null,
    };
    localStorage.setItem(V3_STATE_KEY, JSON.stringify(out));
    return true;
  } catch (_) { return false; }
}

export function loadPendingPay() {
  try {
    const raw = sessionStorage.getItem(PENDING_PAY_KEY) || localStorage.getItem(PENDING_PAY_KEY);
    if (!raw) return null;
    const o = JSON.parse(raw);
    return (o && o.orderId) ? o : null;
  } catch (_) { return null; }
}
export function savePendingPay(p) {
  try { sessionStorage.setItem(PENDING_PAY_KEY, JSON.stringify(p)); } catch (_) {}
  try { localStorage.setItem(PENDING_PAY_KEY, JSON.stringify(p)); } catch (_) {}
}
export function clearPendingPay() {
  try { sessionStorage.removeItem(PENDING_PAY_KEY); } catch (_) {}
  try { localStorage.removeItem(PENDING_PAY_KEY); } catch (_) {}
}

/* ---------- 채팅 저장 (v158과 같은 키·같은 모양) ---------- */
export function loadChatStore() {
  try {
    const o = JSON.parse(localStorage.getItem(CHAT_KEY) || '{}');
    return (o && typeof o === 'object') ? o : {};
  } catch (_) { return {}; }
}
export function saveChatStore(store) {
  try { localStorage.setItem(CHAT_KEY, JSON.stringify(store || {})); return true; } catch (_) { return false; }
}

/* ---------- 이용권 ---------- */
export function addPass(state, passId, orderId, amount) {
  const today = isoToday();
  const isPack = passId === 'p10';
  const pass = {
    id: `pass-${orderId || Date.now()}`,
    passId: isPack ? 'p10' : 'p1',
    name: isPack ? '10회 이용권' : '방문 재활 1회',
    total: isPack ? 10 : 1,
    remaining: isPack ? 10 : 1,
    purchased: today,
    expire: expiryIso(today, 90),
    amount: Number(amount) || (isPack ? 900000 : 90000),
    status: 'active',
  };
  state.passes = [pass, ...(state.passes || [])];
  return pass;
}

export function remainingSessions(state) {
  return (state.passes || []).reduce((n, p) => n + (p && p.status === 'active' && Number(p.remaining) > 0 ? Number(p.remaining) : 0), 0);
}

/* 이용권 사용 — 예약에 쓸 수 있는(잔여 > 0 · 유효기간 남음) 가장 빠른 만료의 이용권 1장 */
export function activePass(state) {
  const today = isoToday();
  const list = (state.passes || []).filter((p) => p && p.status === 'active' && Number(p.remaining) > 0 && (!p.expire || String(p.expire) >= today));
  list.sort((a, b) => String(a.expire || '9999').localeCompare(String(b.expire || '9999')));
  return list[0] || null;
}

export function usePass(state, passId) {
  const list = state.passes || [];
  const p = list.find((x) => x && x.id === passId && Number(x.remaining) > 0);
  if (!p) return null;
  p.remaining = Number(p.remaining) - 1;
  p.used = (Number(p.used) || 0) + 1;
  p.status = p.remaining > 0 ? 'active' : 'exhausted';
  p.lastUsedAt = new Date().toISOString();
  return p;
}

export function restorePass(state, passId) {
  const list = state.passes || [];
  const p = list.find((x) => x && x.id === passId);
  if (!p) return null;
  p.remaining = Number(p.remaining) + 1;
  p.used = Math.max(0, (Number(p.used) || 0) - 1);
  p.status = 'active';
  return p;
}

/* ---------- 예약 ---------- */
export function makeBooking(partial) {
  const b = Object.assign({
    id: '', serverId: '', orderId: '', status: 'requested',
    partnerId: 'A', planId: 'eval', dateIso: '', time: '',
    name: '', phone: '', addr: '', memo: '', pay: '카드 결제',
    amount: 0, paymentStatus: '', receiptUrl: '', method: '', approvedAt: '',
    createdAt: new Date().toISOString(), updatedAt: '',
  }, partial || {});
  b.phone = normPhone(b.phone || '') || digits(b.phone || '');
  return b;
}

export function activeBooking(state) {
  const r = state.reservation || {};
  if (!r.id) return null;
  return (state.bookings || []).find((b) => b.id === r.id) || null;
}

export function upsertBooking(state, booking) {
  const list = state.bookings || (state.bookings = []);
  const i = list.findIndex((b) => b && (b.id === booking.id || (booking.serverId && b.serverId === booking.serverId)));
  if (i >= 0) list[i] = Object.assign({}, list[i], booking);
  else list.unshift(booking);
  return i >= 0 ? list[i] : booking;
}

/* 서버 /api/intake/mine 응답을 v3 상태에 반영 (로그인 세션 필요) */
export function applyMine(state, items, freeEvalUsed) {
  let updated = 0;
  if (freeEvalUsed === true) state.evalUsed = true;
  if (!Array.isArray(items)) return updated;
  items.forEach((it) => {
    if (!it || it.kind !== 'booking') return;
    if (it.passId === 'consult') return; // 전화로 답변받기는 예약이 아니다
    const list = state.bookings || [];
    const b = list.find((x) => x && ((it.id && x.serverId === it.id) || (it.localNo && x.id === it.localNo) || (it.localNo && x.orderId === it.localNo)));
    if (!b) return;
    const before = `${b.status}|${b.dateIso || ''}|${b.time || ''}`;
    b.serverId = it.id || b.serverId;
    b.serverStatus = it.status || '';
    const mapped = mapServerStatus(it.status);
    if (mapped && mapped !== b.status) b.status = mapped;
    if (it.date && String(it.date).slice(0, 10) !== b.dateIso) b.dateIso = String(it.date).slice(0, 10);
    if (it.time && it.time !== b.time) b.time = it.time;
    if (it.paymentStatus && !b.paymentStatus) b.paymentStatus = it.paymentStatus;
    b.updatedAt = it.updatedAt || it.receivedAt || b.updatedAt || '';
    if (before !== `${b.status}|${b.dateIso || ''}|${b.time || ''}`) updated += 1;
  });
  const r = state.reservation || {};
  const cur = (state.bookings || []).find((b) => b && b.id === r.id);
  if (cur) state.reservation = Object.assign({}, r, cur);
  return updated;
}

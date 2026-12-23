// 똑똑쌤 v3 — v162 서버 실데이터 캐시·로더 (relay v2.7)
//   · 채팅(/api/chat/messages) · 기록(/api/records) · 후기(/api/reviews) · 포인트(/api/points)
//   · 성공하면 state 에 마지막 응답을 캐시로 남기고, 실패(오프라인)하면 캐시만 정직하게 보여준다. 가짜 데이터는 만들지 않는다.
//   · v162 P0 핫픽스: 진행 중(in-flight) 요청은 하나만 두고 모든 호출자가 그 Promise 를 공유한다(디듀프).
//     loading 중 반환값에는 항상 cached:true · loading:true 를 포함하고, 성공 반환에는 fresh:true 를 붙여
//     호출부의 `r.ok && !r.cached → rerender` 가 렌더 폭주(무한 마이크로태스크 루프)로 번지지 않게 한다.
//     (v161: loading 반환에 cached 가 없어 render→mount→loadReviews→rerender 폭주 → 약 14초 뒤 렌더러 크래시)
import { api } from './api.js';
import { sessionToken } from './auth.js';

export const live = {
  reviews: { at: 0, items: [], summary: { count: 0, avgStars: 0 }, loaded: false, loading: false, error: '' },
  records: { at: 0, records: [], loaded: false, loading: false, error: '' },
  points: { at: 0, balance: 0, ledger: [], loaded: false, loading: false, error: '' },
  chat: { bookingId: '', at: 0, msgs: [], loaded: false, loading: false, error: '' },
};

/* 진행 중인 요청 1개 — mount()·타이머·수동 새로고침이 같은 fetch 를 중복 호출하지 않도록 공유한다. */
const inflight = { reviews: null, records: null, points: null, chat: null };

export function reviewsForTeacher(items, p) {
  if (!p) return [];
  const nm = String(p.name || '').trim();
  const short = String(p.shortName || nm).trim();
  return (items || []).filter((r) => {
    if (r.teacherId && r.teacherId === p.id) return true;
    const tn = String(r.teacherName || '').trim();
    return !!(tn && (tn === nm || tn === short || tn.indexOf(short) === 0 || tn.indexOf(nm) !== -1));
  });
}

export function reviewSummaryOf(items) {
  const list = items || [];
  const stars = list.map((r) => Number(r.stars) || 0).filter((n) => n > 0);
  const avg = stars.length ? Math.round((stars.reduce((a, b) => a + b, 0) / stars.length) * 10) / 10 : 0;
  return { count: list.length, avgStars: avg };
}

export function loadReviews(ctx, force) {
  const cur = live.reviews;
  if (!force && cur.loaded && Date.now() - cur.at < 60000) return Promise.resolve({ ok: true, cached: true, items: cur.items, summary: cur.summary });
  if (cur.loading) return inflight.reviews || Promise.resolve({ ok: true, cached: true, loading: true, items: cur.items, summary: cur.summary });
  cur.loading = true;
  const p = api.reviews({}, { auth: false }).then((d) => {
    if (inflight.reviews === p) inflight.reviews = null;
    live.reviews = { at: Date.now(), items: d.items || [], summary: d.summary || { count: 0, avgStars: 0 }, loaded: true, loading: false, error: '' };
    if (ctx && ctx.state) { ctx.state.reviewsCache = { at: live.reviews.at, items: live.reviews.items, summary: live.reviews.summary }; ctx.save(); }
    return { ok: true, fresh: true, items: live.reviews.items, summary: live.reviews.summary };
  }).catch((err) => {
    if (inflight.reviews === p) inflight.reviews = null;
    cur.loading = false;
    cur.error = (err && err.code) || 'network';
    let cached = false;
    if (ctx && ctx.state && ctx.state.reviewsCache && !cur.items.length) {
      cur.items = ctx.state.reviewsCache.items || [];
      cur.summary = ctx.state.reviewsCache.summary || { count: 0, avgStars: 0 };
      cur.loaded = true;
      cached = true;
    }
    return { ok: false, error: cur.error, items: cur.items, summary: cur.summary, cached };
  });
  inflight.reviews = p;
  return p;
}

/* 선생님 기록 — 로그인(OTP 토큰) 필요. 실패하면 마지막으로 받은 기록만 보여준다. */
export function loadRecords(ctx, force) {
  if (!sessionToken()) return Promise.resolve({ ok: false, error: 'guest', records: (ctx && ctx.state.recordsCache && ctx.state.recordsCache.records) || [] });
  const cur = live.records;
  if (!force && cur.loaded && Date.now() - cur.at < 30000) return Promise.resolve({ ok: true, cached: true, records: cur.records });
  if (cur.loading) return inflight.records || Promise.resolve({ ok: true, cached: true, loading: true, records: cur.records });
  cur.loading = true;
  const p = api.records(null, { auth: true }).then((d) => {
    if (inflight.records === p) inflight.records = null;
    live.records = { at: Date.now(), records: d.records || [], loaded: true, loading: false, error: '' };
    if (ctx && ctx.state) { ctx.state.recordsCache = { at: live.records.at, records: live.records.records }; ctx.save(); }
    return { ok: true, fresh: true, records: live.records.records };
  }).catch((err) => {
    if (inflight.records === p) inflight.records = null;
    cur.loading = false;
    cur.error = (err && err.code) || 'network';
    let cached = false;
    const c = ctx && ctx.state && ctx.state.recordsCache;
    if (c && c.records && !(cur.records && cur.records.length)) {
      cur.records = c.records;
      cached = true;
    }
    return { ok: false, error: cur.error, records: cur.records || [], cached };
  });
  inflight.records = p;
  return p;
}

/* 포인트 원장 — 로그인 필요. 잔액은 서버 원장 합계가 기준이다. */
export function loadPoints(ctx, force) {
  if (!sessionToken()) return Promise.resolve({ ok: false, error: 'guest', balance: (ctx && ctx.state.points) || 0, ledger: [] });
  const cur = live.points;
  if (!force && cur.loaded && Date.now() - cur.at < 30000) return Promise.resolve({ ok: true, cached: true, balance: cur.balance, ledger: cur.ledger });
  if (cur.loading) return inflight.points || Promise.resolve({ ok: true, cached: true, loading: true, balance: cur.balance, ledger: cur.ledger });
  cur.loading = true;
  const p = api.points({ auth: true }).then((d) => {
    if (inflight.points === p) inflight.points = null;
    const ledger = d.ledger || [];
    live.points = { at: Date.now(), balance: Number(d.balance) || 0, ledger, loaded: true, loading: false, error: '' };
    if (ctx && ctx.state) {
      ctx.state.points = Number(d.balance) || 0;
      ctx.state.pointsLedger = { at: live.points.at, balance: live.points.balance, ledger };
      ctx.save();
    }
    return { ok: true, fresh: true, balance: live.points.balance, ledger };
  }).catch((err) => {
    if (inflight.points === p) inflight.points = null;
    cur.loading = false;
    cur.error = (err && err.code) || 'network';
    let cached = false;
    const c = ctx && ctx.state && ctx.state.pointsLedger;
    if (c && Array.isArray(c.ledger)) {
      cur.ledger = c.ledger; cur.balance = Number(c.balance) || 0; cached = true;
    }
    return { ok: false, error: cur.error, balance: cur.balance, ledger: cur.ledger || [], cached };
  });
  inflight.points = p;
  return p;
}

/* 1:1 채팅 — 예약 확정(또는 완료) 건의 bookingId(서버 BK…) 기준. */
export function loadChat(bookingId, force) {
  if (!bookingId) return Promise.resolve({ ok: false, error: 'no_booking', msgs: [] });
  if (live.chat.bookingId !== bookingId) { live.chat = { bookingId, at: 0, msgs: [], loaded: false, loading: false, error: '' }; inflight.chat = null; }
  const cur = live.chat;
  if (cur.loading) return inflight.chat || Promise.resolve({ ok: true, cached: true, loading: true, msgs: cur.msgs });
  if (!force && cur.loaded && Date.now() - cur.at < 2500) return Promise.resolve({ ok: true, cached: true, msgs: cur.msgs });
  cur.loading = true;
  const p = api.chatMessages(bookingId, { auth: true }).then((d) => {
    if (inflight.chat === p) inflight.chat = null;
    const same = live.chat.bookingId === bookingId;
    if (same) live.chat = { bookingId, at: Date.now(), msgs: d.messages || [], loaded: true, loading: false, error: '' };
    return { ok: true, fresh: true, msgs: same ? live.chat.msgs : (d.messages || []) };
  }).catch((err) => {
    if (inflight.chat === p) inflight.chat = null;
    const same = live.chat.bookingId === bookingId;
    if (same) { cur.loading = false; cur.error = (err && err.code) || 'network'; }
    return { ok: false, error: (err && err.code) || 'network', msgs: same ? cur.msgs : [] };
  });
  inflight.chat = p;
  return p;
}

export function sendChat(bookingId, text) { return api.chatSend(bookingId, text); }
export function submitReview(payload) { return api.reviewCreate(payload); }

/* 서버 상태 새로고침 — 결과 배열 대신 요약({ ok, fresh, results })을 돌려준다.
   fresh=true 인 항목(새로 받은 실데이터)이 있을 때만 호출부가 다시 그린다. */
export function refreshServerState(ctx) {
  const jobs = [loadReviews(ctx, true)];
  if (sessionToken()) { jobs.push(loadRecords(ctx, true)); jobs.push(loadPoints(ctx, true)); }
  return Promise.all(jobs).then((rs) => {
    const list = Array.isArray(rs) ? rs : [];
    const fresh = list.some((r) => r && r.ok && !r.cached && !r.loading);
    const ok = list.some((r) => r && r.ok && !r.loading);
    return { ok, fresh, results: list };
  });
}

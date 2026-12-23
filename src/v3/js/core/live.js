// 똑똑쌤 v3 — v161 서버 실데이터 캐시·로더 (relay v2.7)
//   · 채팅(/api/chat/messages) · 기록(/api/records) · 후기(/api/reviews) · 포인트(/api/points)
//   · 성공하면 state 에 마지막 응답을 캐시로 남기고, 실패(오프라인)하면 캐시만 정직하게 보여준다. 가짜 데이터는 만들지 않는다.
import { api } from './api.js';
import { sessionToken } from './auth.js';

export const live = {
  reviews: { at: 0, items: [], summary: { count: 0, avgStars: 0 }, loaded: false, loading: false, error: '' },
  records: { at: 0, records: [], loaded: false, loading: false, error: '' },
  points: { at: 0, balance: 0, ledger: [], loaded: false, loading: false, error: '' },
  chat: { bookingId: '', at: 0, msgs: [], loaded: false, loading: false, error: '' },
};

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
  if (!force && live.reviews.loaded && Date.now() - live.reviews.at < 60000) return Promise.resolve({ ok: true, cached: true, items: live.reviews.items, summary: live.reviews.summary });
  if (live.reviews.loading) return Promise.resolve({ ok: true, loading: true, items: live.reviews.items, summary: live.reviews.summary });
  live.reviews.loading = true;
  return api.reviews({}, { auth: false }).then((d) => {
    live.reviews = { at: Date.now(), items: d.items || [], summary: d.summary || { count: 0, avgStars: 0 }, loaded: true, loading: false, error: '' };
    if (ctx && ctx.state) { ctx.state.reviewsCache = { at: live.reviews.at, items: live.reviews.items, summary: live.reviews.summary }; ctx.save(); }
    return { ok: true, items: live.reviews.items, summary: live.reviews.summary };
  }).catch((err) => {
    live.reviews.loading = false;
    live.reviews.error = (err && err.code) || 'network';
    let cached = false;
    if (ctx && ctx.state && ctx.state.reviewsCache && !live.reviews.items.length) {
      live.reviews.items = ctx.state.reviewsCache.items || [];
      live.reviews.summary = ctx.state.reviewsCache.summary || { count: 0, avgStars: 0 };
      live.reviews.loaded = true;
      cached = true;
    }
    return { ok: false, error: live.reviews.error, items: live.reviews.items, summary: live.reviews.summary, cached };
  });
}

/* 선생님 기록 — 로그인(OTP 토큰) 필요. 실패하면 마지막으로 받은 기록만 보여준다. */
export function loadRecords(ctx, force) {
  if (!sessionToken()) return Promise.resolve({ ok: false, error: 'guest', records: (ctx && ctx.state.recordsCache && ctx.state.recordsCache.records) || [] });
  if (!force && live.records.loaded && Date.now() - live.records.at < 30000) return Promise.resolve({ ok: true, cached: true, records: live.records.records });
  if (live.records.loading) return Promise.resolve({ ok: true, loading: true, records: live.records.records });
  live.records.loading = true;
  return api.records(null, { auth: true }).then((d) => {
    live.records = { at: Date.now(), records: d.records || [], loaded: true, loading: false, error: '' };
    if (ctx && ctx.state) { ctx.state.recordsCache = { at: live.records.at, records: live.records.records }; ctx.save(); }
    return { ok: true, records: live.records.records };
  }).catch((err) => {
    live.records.loading = false;
    live.records.error = (err && err.code) || 'network';
    let cached = false;
    const c = ctx && ctx.state && ctx.state.recordsCache;
    if (c && c.records && !(live.records.records && live.records.records.length)) {
      live.records.records = c.records;
      cached = true;
    }
    return { ok: false, error: live.records.error, records: live.records.records || [], cached };
  });
}

/* 포인트 원장 — 로그인 필요. 잔액은 서버 원장 합계가 기준이다. */
export function loadPoints(ctx, force) {
  if (!sessionToken()) return Promise.resolve({ ok: false, error: 'guest', balance: (ctx && ctx.state.points) || 0, ledger: [] });
  if (!force && live.points.loaded && Date.now() - live.points.at < 30000) return Promise.resolve({ ok: true, cached: true, balance: live.points.balance, ledger: live.points.ledger });
  if (live.points.loading) return Promise.resolve({ ok: true, loading: true, balance: live.points.balance, ledger: live.points.ledger });
  live.points.loading = true;
  return api.points({ auth: true }).then((d) => {
    const ledger = d.ledger || [];
    live.points = { at: Date.now(), balance: Number(d.balance) || 0, ledger, loaded: true, loading: false, error: '' };
    if (ctx && ctx.state) {
      ctx.state.points = Number(d.balance) || 0;
      ctx.state.pointsLedger = { at: live.points.at, balance: live.points.balance, ledger };
      ctx.save();
    }
    return { ok: true, balance: live.points.balance, ledger };
  }).catch((err) => {
    live.points.loading = false;
    live.points.error = (err && err.code) || 'network';
    let cached = false;
    const c = ctx && ctx.state && ctx.state.pointsLedger;
    if (c && Array.isArray(c.ledger)) {
      live.points.ledger = c.ledger; live.points.balance = Number(c.balance) || 0; cached = true;
    }
    return { ok: false, error: live.points.error, balance: live.points.balance, ledger: live.points.ledger || [], cached };
  });
}

/* 1:1 채팅 — 예약 확정(또는 완료) 건의 bookingId(서버 BK…) 기준. */
export function loadChat(bookingId, force) {
  if (!bookingId) return Promise.resolve({ ok: false, error: 'no_booking', msgs: [] });
  if (live.chat.bookingId !== bookingId) live.chat = { bookingId, at: 0, msgs: [], loaded: false, loading: false, error: '' };
  if (live.chat.loading) return Promise.resolve({ ok: true, loading: true, msgs: live.chat.msgs });
  if (!force && live.chat.loaded && Date.now() - live.chat.at < 2500) return Promise.resolve({ ok: true, cached: true, msgs: live.chat.msgs });
  live.chat.loading = true;
  return api.chatMessages(bookingId, { auth: true }).then((d) => {
    live.chat = { bookingId, at: Date.now(), msgs: d.messages || [], loaded: true, loading: false, error: '' };
    return { ok: true, msgs: live.chat.msgs };
  }).catch((err) => {
    live.chat.loading = false;
    live.chat.error = (err && err.code) || 'network';
    return { ok: false, error: live.chat.error, msgs: live.chat.msgs };
  });
}

export function sendChat(bookingId, text) { return api.chatSend(bookingId, text); }
export function submitReview(payload) { return api.reviewCreate(payload); }

export function refreshServerState(ctx) {
  const jobs = [loadReviews(ctx, true)];
  if (sessionToken()) { jobs.push(loadRecords(ctx, true)); jobs.push(loadPoints(ctx, true)); }
  return Promise.all(jobs);
}

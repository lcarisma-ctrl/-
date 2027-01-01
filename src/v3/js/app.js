// 똑똑쌤 v3 (환자 앱 본체 · v158 운영 기능 이관) — 앱 셸
// 하단 5탭(홈·찾기·기록·상담·마이) + 스택 화면(상세·예약·완료·채팅)
import { icon } from './icons.js';
import { REGIONS, PARTNERS, PLANS, DAY_KO, RESERVATION_STATUS, reservationStatusOf, BRAND, POLICY, isPartnerReviewing, isPartnerBookable, hasBookablePartner, consultTypeForPlan, refreshApprovedPartners, applyApprovedPartners } from './data.js';
import * as sheets from './sheets.js';
import * as Home from './screens/home.js';
import * as Find from './screens/find.js';
import * as Detail from './screens/detail.js';
import * as Booking from './screens/booking.js';
import * as Done from './screens/done.js';
import * as Consult from './screens/consult.js';
import * as Records from './screens/records.js';
import * as My from './screens/my.js';
import * as Chat from './screens/chat.js';
import * as Settings from './screens/settings.js';
import * as Apply from './screens/apply.js';
import { api } from './core/api.js';
import * as auth from './core/auth.js';
import * as store from './core/store.js';
import * as pay from './core/pay.js';
import * as live from './core/live.js';
import * as Gate from './core/gate.js';

const SCREENS = { home: Home, find: Find, detail: Detail, booking: Booking, done: Done, consult: Consult, records: Records, my: My, chat: Chat, settings: Settings, apply: Apply };
/* v231 — 추천안 A: 하단 5칸 [홈][찾기][＋시작][관리][마이] · 채팅(상담)은 상단 헤더 채팅 아이콘 + ＋ 시작 시트로 이동 */
const TABS = ['home', 'find', 'start', 'records', 'my'];
const TAB_LABEL = { home: '홈', find: '찾기', start: '시작', records: '관리', my: '마이' };
const TAB_ICON = { home: 'home', find: 'users', records: 'cal-check', my: 'user' };
const TAB_OF = { home: 'home', find: 'find', detail: 'find', records: 'records', consult: null, chat: null, my: 'my', settings: 'my', booking: null, done: null, apply: null };
const STACK = new Set(['detail', 'booking', 'done', 'chat', 'consult', 'settings', 'apply']); // v232 — 채팅 리스트·방도 몰입 화면(탭바 숨김 · 상단 ← 로 나감) · v238 설정 전용 화면
const STAGE_STEP = { home: 'home', find: 'find', detail: 'find', records: 'records', consult: 'consult', chat: 'consult', booking: 'booking', done: 'booking', my: 'my', settings: 'my', apply: 'home' };

const FONT_KEY = 'ttokttok.fontScale';

const app = document.getElementById('app');const scrollEl = document.getElementById('scroll');
const screenEl = document.getElementById('screen');
const fixedEl = document.getElementById('fixed');
const tabbar = document.getElementById('tabbar');
const toastEl = document.getElementById('toast');

const freshBooking = () => ({
  step: 1, partnerId: 'A', product: 'eval', dateIso: '', time: null,
  name: '', phone: '', addr: '', memo: '', pay: '토스페이먼츠', agree: false,
});

const state = {
  favs: new Set(),
  homeRegion: 'ilsandong',
  homeCond: '전체',
  find: { cond: '전체', region: 'all', gender: '전체', career: '전체', day: '전체', time: '전체', q: '', sort: 'recommend', favOnly: false, twoCol: false },
  booking: freshBooking(),
  // 예약 상태값 (none / requested / confirmed) — 선생님·관리자 앱과 공유하는 기준값
  reservation: { id: '', status: 'none', partnerId: null, planId: null, dateIso: '', time: '', name: '', phone: '', addr: '', memo: '', pay: '' },
  bookings: [],
  passes: [],
  points: 0,
  evalUsed: false,
  chat: { messages: [] },
  tools: { fall: null, chair: null },
  consult: { type: '첫 방문 평가', agree: false, teacherId: null, planId: '', done: false, lastId: '', name: '', phone: '', body: '', time: '아무 때나 괜찮아요', part: '', phase: '', doctorNote: '', doctorMemo: '', goal: '', contextQ: '', proxy: false, relation: '', targetName: '', targetAge: '', targetRegion: '', proxyConsent: false, surgeryKind: '', sensitiveConsent: false },
  /* v192 — 보호자 리포트 공유 대상(본인 / 보호자 / 본인·보호자 함께) */
  reportTarget: '',
  regionNotice: [],
  teacherNotice: [],
  profileName: '',
  profile: { name: '', guardianName: '', guardianPhone: '', email: '' },
  addresses: [],
  notifPrefs: { booking: true, chat: true, promo: false },
  consents: [],
  payReturn: null,
  /* v161 — 서버 캐시·기능 기억 */
  recordsCache: null,
  reviewsCache: null,
  pointsLedger: null,
  tutorialSeen: false,
  recentSearch: [],
  coupons: [],
  cards: [],
  draft: null,
  visitTrack: [],
  /* v170 — 날짜별 몸 상태 기록(불편감 0~10 · 움직임 범위 · 메모) · 기록 탭에서 보고 있는 날짜 */
  selfLogs: {},
  recDate: '',
  /* v175 — 관리 탭 상단 세그먼트(일정 | 기록) */
  manageTab: 'schedule',
  /* v238 — 관리 탭 상태 필터 칩(일정: all/upcoming/done/canceled · 기록: all/journal/assessment/goal) */
  manageBkFilter: 'all',
  manageLogFilter: 'all',
  consentSheet: null,
  bookmark: null,
  callbacks: [],
  chatServer: { bookingId: '', messages: [] },
  /* v242 — 선생님 지원서(본 앱 안 2단계) */
  apply: null,
};

let stack = [];
let currentRoute = null;
let currentName = 'home';
let lastHash = null;
let pendingAnchor = null;
/* v181 — anchor(예: 홈 FAQ → 상담 #faq)로 이동한 직후 데이터 도착 등으로 같은 화면이 다시 그려질 때
   scrollTop=0 으로 되돌아가지 않게 잠깐 기억한다 */
let anchorHold = null;
let leaveHooks = [];
let prevScreenFor174 = '';
/* v246 — 상담 화면을 어디서 들어왔는지(홈·찾기·관리·마이·상세·예약…) 기억해 뒤로가기에서 그 화면으로 돌려보낸다 */
let consultOrigin246 = 'home';
let toastTimer = null;
let toastHash = null; // v167 — 토스트가 떠 있던 화면. 화면이 바뀌면 이전 토스트를 즉시 지운다
/* v218 — 모션: 감속 설정 · 이전 화면 이름(화면 전환 방향 판단) */
const REDUCE = (typeof window !== 'undefined' && window.matchMedia) ? window.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
let prevNameForMotion = '';

/* ---------- v162 P0 핫픽스 — 렌더 폭주 안전장치 ----------
   · renderCount/requestRender: 비동기 로더 응답으로 인한 재렌더를 한 마이크로태스크 틱에 1회로 합친다(디듀프).
   · 렌더 가드: 500ms 안에 40회를 넘기면 런어웨이 루프로 보고 그 wave 를 끊는다(최후 방어선). */
let renderCount = 0;
let renderGuarded = 0;
let renderQueue = [];
let renderQueued = false;
function requestRender() {
  if (renderQueued) return;
  renderQueued = true;
  const run = () => { renderQueued = false; render(); };
  if (typeof Promise !== 'undefined') Promise.resolve().then(run); else setTimeout(run, 0);
}

/* ---------- 글자 크기 (루트 폰트 스케일) ---------- */
/* v230 — 대표님 지시: 마이의 글자 크기 설정 메뉴 제거 · 항상 기본(md, 17.6px 루트)으로 고정.
   예전에 기기에 sm/lg 가 저장돼 있어도 무시하고 md 로 그린다. */
function currentFontScale() {
  return 'md';
}
function applyFontScale() {
  document.documentElement.setAttribute('data-font-scale', 'md');
  try { localStorage.removeItem(FONT_KEY); } catch (_) {}
  /* v182 — 선생님·운영 화면(ops)도 같은 글자 크기로 열리게 ops의 글자 크기 키에 함께 적어 둔다(md ↔ ops lg) */
  try { localStorage.setItem('ttokttok_textsize_v1', 'lg'); } catch (_) {}
  return 'md';
}

/* ---------- 탭바 ---------- */
/* v231 — 5번째 칸에 가운데 '＋ 시작' 허브(탭이 아니라 메뉴 버튼 · aria-current 없음) */
tabbar.innerHTML = TABS.map((id) => (id === 'start'
  ? `<button class="tab tab-plus" type="button" id="tabStart" data-tab="start" aria-label="시작하기 메뉴 열기" aria-haspopup="dialog" aria-expanded="false">
      <span class="tab-plus-circle" aria-hidden="true">${icon('plus', { size: 24, stroke: 2 })}</span>
      <span class="tab-plus-label">${TAB_LABEL.start}</span>
    </button>`
  : `<button class="tab" type="button" data-tab="${id}" aria-label="${TAB_LABEL[id]}" aria-current="false">
    <span class="tab-ic-wrap">${icon(TAB_ICON[id], { size: 24, stroke: 2 })}</span><span>${TAB_LABEL[id]}</span>
  </button>`)).join('');

/* ---------- 날짜 ---------- */
function dateAt(idx) {
  const d = new Date();
  d.setHours(12, 0, 0, 0);
  d.setDate(d.getDate() + idx);
  return d;
}
function dateLabel(idx) {
  if (idx === null || idx === undefined || idx === '') return '';
  const d = dateAt(Number(idx));
  const pre = Number(idx) === 0 ? '오늘' : Number(idx) === 1 ? '내일' : Number(idx) === 2 ? '모레' : '';
  return `${pre ? `${pre} ` : ''}${d.getMonth() + 1}월 ${d.getDate()}일 (${DAY_KO[d.getDay()]})`;
}
function dateLabelIso(iso) {
  const off = store.offsetOfIso(iso);
  if (off === null) return '';
  return dateLabel(off);
}
function dayName(idx) { return DAY_KO[dateAt(idx).getDay()]; }

/* ---------- 선생님 호칭 (중복 '선생님' 방지) ---------- */
function hasBatchim(s) {
  const t = String(s || '').trim();
  if (!t) return false;
  const c = t.charCodeAt(t.length - 1);
  if (c < 0xAC00 || c > 0xD7A3) return false;
  return (c - 0xAC00) % 28 !== 0;
}
/* '파트너 선생님 A' → '파트너 선생님 A' (이미 '선생님'이 있으면 그대로) */
function teacherLabel(p) {
  const n = String((p && p.name) || '').trim();
  if (!n) return '담당 선생님';
  return n.includes('선생님') ? n : `${n} 선생님`;
}
/* 주제형: '파트너 선생님 A는' / '김하늘 선생님은' */
function teacherTopic(p) {
  const n = String((p && p.name) || '').trim();
  const label = teacherLabel(p);
  if (n.includes('선생님')) return label + (hasBatchim(n) ? '은' : '는');
  return label + '은';
}
/* 주어형: '파트너 선생님 A가' / '김하늘 선생님이' */
function teacherSubject(p) {
  const n = String((p && p.name) || '').trim();
  const label = teacherLabel(p);
  if (n.includes('선생님')) return label + (hasBatchim(n) ? '이' : '가');
  return label + '이';
}
/* '…과/와' */
function teacherAnd(p) {
  const label = teacherLabel(p);
  const last = label.slice(-1);
  return label + (hasBatchim(last) ? '과' : '와');
}

/* 선생님 계정 여부 — v158 과 같은 기준(세션 역할 · 가입기록 therapist · 승인된 선생님 프로필) */
function teacherRoleOf() {
  try {
    const s = auth.currentSession();
    const ph = s ? auth.normPhone(s.phone || '') : '';
    const r = String((s && s.role) || '').toLowerCase();
    if (r === 'teacher' || r === 'therapist' || r === 'partner') return true;
    const sg = auth.readSignup();
    if (sg && sg.role === 'therapist' && (!ph || auth.normPhone(sg.phone || '') === ph)) return true;
    if (ph) {
      const pt = JSON.parse(localStorage.getItem('ttokttok_partner_v1') || 'null');
      if (pt && auth.normPhone(pt.phone || '') === ph && /^(approved|active|verified)$/.test(String(pt.status || pt.activity || ''))) return true;
    }
  } catch (_) {}
  return false;
}

/* ---------- ctx ---------- */
const ctx = {
  state,
  sheets,
  go(route, opts = {}) {
    if (opts.push && currentRoute) stack.push(currentRoute);
    pendingAnchor = opts.anchor || null;
    const target = `#/${route}`;
    /* v175 — 왼쪽 패널 단계 타일·하단 탭 강조는 해시 변경을 기다리지 않고 누른 즉시 바꾼다 */
    const rname = String(route || '').split('/')[0];
    if (SCREENS[rname]) { syncStageSteps(rname); syncTabbar(rname); }
    if (location.hash === target) render();
    else location.hash = target;
  },
  back(fallback = 'home') {
    /* v246 — 상담 화면은 들어온 화면으로 정확히 복귀(스택이 비어 있을 때) · 다른 화면은 기존 fallback 유지 */
    const consultBack246 = currentName === 'consult' ? consultOrigin246 : '';
    const prev = stack.pop() || consultBack246 || fallback;
    const rname = String(prev || fallback).split('/')[0];
    if (SCREENS[rname]) { syncStageSteps(rname); syncTabbar(rname); }
    location.hash = `#/${prev || fallback}`;
  },
  toast(msg) {
    /* v182 — 빈 토스트 방지: 내용이 없으면 띄우지 않고, 사라질 때 문구도 비운다
       v218 — 글자 수 기반 유지 시간(2.6~5.2초)으로 읽을 시간을 보장한다 */
    if (msg == null || !String(msg).trim()) return;
    const text = String(msg);
    clearTimeout(toastTimer);
    toastEl.textContent = text;
    toastEl.classList.remove('is-show');
    void toastEl.offsetWidth;
    toastEl.classList.add('is-show');
    toastHash = location.hash;
    const hold = Math.max(2600, Math.min(5200, 1500 + [...text].length * 70));
    toastTimer = setTimeout(() => {
      toastEl.classList.remove('is-show');
      toastHash = null;
      setTimeout(() => { if (!toastEl.classList.contains('is-show')) toastEl.textContent = ''; }, 200);
    }, hold);
  },
  /* v167 — 심사 중 선생님 판정·예약 진입 도우미(심사 중이면 예약·결제 대신 상담으로) */
  isReviewing(id) { return isPartnerReviewing(PARTNERS.find((x) => x.id === id) || PARTNERS[0]); },
  hasBookable() { return PARTNERS.some(isPartnerBookable); },
  /* v217 — 상담 전환 공통(예약 준비 중·보험 미계약): 상품 맥락을 유지한 채 상담 화면으로 보낸다 */
  _consultForBooking(planId, toastMsg) {
    const pid = ['eval', 'once', 'pack', 'pass'].includes(String(planId || '')) ? planId : (state.booking && state.booking.product) || 'eval';
    state.consult = Object.assign({}, state.consult, { planId: pid, type: pid === 'eval' ? '첫 방문 평가' : '가격·이용권' });
    state._consultKeepPlan = true;
    ctx.go('consult');
    if (toastMsg) ctx.toast(toastMsg);
    return false;
  },
  /* v217 — 예약 시작 단일 경로.
     · 예약 가능(bookable) 선생님이 지정됐거나 현재 partnerId 가 가능하면 그 선생님의 booking/{id} 로
     · 예약 가능한 선생님이 전체 1명이면 그 선생님의 booking/{id} 로 (홈처럼 선생인 미지정 호출)
     · 여럿이면 선생님을 먼저 고르도록 find 로 안내
     · 예약 가능한 선생님이 없으면(심사 중·보험 미계약) 상담 안내 토스트와 함께 consult 로 */
  bookOrConsult(planId, partnerId) {
    const bookableList = PARTNERS.filter(isPartnerBookable);
    const cur = partnerId ? PARTNERS.find((x) => x.id === partnerId) : PARTNERS.find((x) => x.id === state.booking.partnerId);
    let target = (cur && isPartnerBookable(cur)) ? cur : null;
    if (!target && !partnerId) {
      if (bookableList.length === 1) target = bookableList[0];
      else if (bookableList.length > 1) {
        state._pendingBookPlan = ['eval', 'once', 'pack', 'pass'].includes(String(planId || '')) ? planId : 'eval';
        ctx.go('find');
        ctx.toast('예약할 선생님을 먼저 골라 주세요');
        return false;
      }
    }
    if (!target) {
      return ctx._consultForBooking(planId, '지금은 예약 준비 중이라 무료 평가 상담만 먼저 받고 있어요');
    }
    state.booking = { ...state.booking, partnerId: target.id, product: planId || state.booking.product || 'eval', step: 1, dateIso: '', time: null, agree: false };
    ctx.go(`booking/${target.id}`);
    return true;
  },
  setFixed(html) { fixedEl.innerHTML = html; },
  rerender() { render(); },
  rerenderSoon() { requestRender(); },
  save() {
    const ok = store.saveV3State(state);
    if (!ok && !state._storageWarned) {
      state._storageWarned = true;
      try { setTimeout(() => { try { ctx.toast('이 기기에 저장하지 못했어요. 저장 공간이 부족하면 브라우저 데이터를 정리해 주세요'); } catch (_) {} }, 30); } catch (_) {}
    }
    return ok;
  },
  region(id) { return REGIONS.find((x) => x.id === id) || REGIONS[0]; },
  regionShort(id) { const r = REGIONS.find((x) => x.id === id); return r ? r.short : ''; },
  partner(id) { return PARTNERS.find((p) => p.id === id) || PARTNERS[0]; },
  plan(id) { return PLANS.find((p) => p.id === id) || PLANS[0]; },
  dateLabel,
  dateLabelIso,
  isoOf(idx) { return store.isoOfOffset(idx); },
  offsetOf(iso) { return store.offsetOfIso(iso); },
  teacherLabel,
  teacherSubject,
  teacherTopic,
  teacherAnd,
  reservationStatus() { return reservationStatusOf(state.reservation.status); },
  /* v173 — 비로그인(게스트·번호 미연결 카카오)에는 예약 확정 대화를 열지 않는다 */
  chatOpen() { return !!(ctx.user().loggedIn && reservationStatusOf(state.reservation.status).chatOpen); },
  setReservationStatus(id) {
    if (!RESERVATION_STATUS[id]) return false;
    state.reservation.status = id;
    app.dataset.reservationStatus = id;
    const cur = (state.bookings || []).find((b) => b.id === state.reservation.id);
    if (cur) cur.status = id;
    ctx.save();
    return true;
  },
  /* 로그인 상태 */
  user() {
    const s = auth.currentSession();
    const admin = auth.isAdmin();
    const teacher = teacherRoleOf();
    if (!s) {
      /* v166 — 카카오만 누르고 번호 미연결 상태(kakaoGuest)를 게스트와 구분한다 */
      const kg = auth.kakaoGuest();
      return { loggedIn: false, phone: '', name: '', masked: '', admin, teacher, kakaoGuest: kg ? { id: kg.id, nickname: kg.nickname || '' } : null };
    }
    const phone = auth.normPhone(s.phone || '');
    const profileName = (state.profile && state.profile.name) || state.profileName;
    const name = profileName || (auth.readSignup() || {}).name || '회원';
    return { loggedIn: true, phone, name, masked: auth.maskPhone(phone), token: String(s.token || ''), admin, teacher, kakao: auth.readKakao() || null };
  },
  logout() {
    auth.logout();
    state.profileName = '';
    /* v165 — 로그아웃 시 이름·번호·주소는 지우고, 고르던 상품·날짜는 남긴다 */
    const bk = state.booking || {};
    state.booking = Object.assign(freshBooking(), {
      partnerId: bk.partnerId || 'A', product: bk.product || 'eval', step: bk.step === 2 ? 2 : 1,
      dateIso: bk.dateIso || '', time: bk.time || null,
    }, { name: '', phone: '', addr: '', memo: '', agree: false });
    /* v174 — 로그아웃 뒤 게스트 화면에 이전 계정의 동의서·자가 측정값이 남지 않게 비운다 */
    state.consentSheet = null;
    state.tools = { fall: null, chair: null, history: [] };
    state.selfLogs = {};
    state.recDate = '';
    state.consult = Object.assign({}, state.consult, { agree: false, teacherId: null });
    state._consultKeepTeacher = false;
    state._consultKeepPlan = false;
    state._consultKeepQ = false;
    /* v180 — 게스트 화면에 이전 계정의 상담 폼 값·문의 완료·전화 요청·최근 검색이 남지 않게 비운다 */
    state.consult = Object.assign({}, state.consult, {
      _draftSavedAt: 0,
      agree: false, teacherId: null, planId: '', done: false, lastId: '',
      name: '', phone: '', body: '', type: '첫 방문 평가', time: '아무 때나 괜찮아요',
      part: '', phase: '', doctorNote: '', doctorMemo: '', goal: '', contextQ: '',
      proxy: false, relation: '', targetName: '', targetAge: '', targetRegion: '', proxyConsent: false, surgeryKind: '', sensitiveConsent: false,
    });
    state.callbacks = [];
    state.recentSearch = [];
    state.regionNotice = [];
    state.payReturn = null;
    state.favs = new Set();
    ctx.save();
    /* v170 — 게이트 통과 플래그를 지우고 기본 로그인 첫 화면(#entryGate)으로 돌아간다 */
    Gate.resetGateSkip();
  },
  /* 회원 탈퇴 직후 — 이 기기의 앱 상태를 처음(게스트)으로 되돌린다 */
  resetAll() {
    state.favs = new Set();
    state.homeRegion = 'ilsandong';
    state.homeCond = '전체';
    state.booking = freshBooking();
    state.reservation = { id: '', status: 'none', partnerId: null, planId: null, dateIso: '', time: '', name: '', phone: '', addr: '', memo: '', pay: '' };
    state.bookings = [];
    state.passes = [];
    state.points = 0;
    state.evalUsed = false;
    state.chat = { messages: [] };
    state.tools = { fall: null, chair: null, history: [] };
    state.consult = { type: '첫 방문 평가', agree: false, teacherId: null, planId: '', done: false, lastId: '', name: '', phone: '', body: '', time: '아무 때나 괜찮아요', part: '', phase: '', doctorNote: '', doctorMemo: '', goal: '', contextQ: '', proxy: false, relation: '', targetName: '', targetAge: '', targetRegion: '', proxyConsent: false, surgeryKind: '', sensitiveConsent: false };
    state.reportTarget = '';
    state._consultKeepTeacher = false;
    state._consultKeepPlan = false;
    state._consultKeepQ = false;
    state._findFavKeep = false;
    state.regionNotice = [];
    state.profileName = '';
    state.profile = { name: '', guardianName: '', guardianPhone: '', email: '' };
    state.addresses = [];
    state.notifPrefs = { booking: true, chat: true, promo: false };
    state.consents = [];
    state.payReturn = null;
    state.recordsCache = null;
    state.reviewsCache = null;
    state.pointsLedger = null;
    state.recentSearch = [];
    state.coupons = [];
    state.cards = [];
    state.draft = null;
    state.visitTrack = [];
    state.selfLogs = {};
    state.recDate = '';
    state.consentSheet = null;
    state.chatServer = { bookingId: '', messages: [] };
    state.booking = freshBooking();
    ctx.go('home');
    render();
  },
  /* 내 예약 상태를 서버와 맞춘다 (로그인 필요) — 자동(비수동) 호출은 진행 중이면 같은 요청을 공유한다 */
  syncMine(manual) {
    const tok = auth.sessionToken();
    const ph = auth.sessionPhone();
    if (!tok || !ph) {
      if (manual) ctx.toast('로그인하면 예약 확정 상태를 확인할 수 있어요');
      return Promise.resolve({ ok: false, reason: 'guest' });
    }
    if (ctx._syncMineP && !manual) return ctx._syncMineP;
    const p = api.intakeMine(tok, ph).then((d) => {
      if (ctx._syncMineP === p) ctx._syncMineP = null;
      const updated = store.applyMine(state, d.items || [], d.freeEvalUsed === true);
      ctx.save();
      if (updated) render();
      if (manual) ctx.toast(updated ? '예약 상태를 최신으로 맞췄어요' : '새로 바뀐 예약 상태가 없어요');
      if (updated || manual) { live.refreshServerState(ctx).then((r) => { if (r && r.fresh) requestRender(); }).catch(() => {}); }
      return { ok: true, updated, count: (d.items || []).length };
    }).catch((err) => {
      if (ctx._syncMineP === p) ctx._syncMineP = null;
      const c = String((err && err.code) || '');
      /* v173 — 서버 토큰(30분) 만료 401이면 조용히 실패하지 않고 재인증 후 같은 새로고침을 이어간다 */
      if (manual && (c === 'auth_required' || c === 'auth_failed')) {
        ctx.openAuth({ intent: 'login', mode: 'phone', phone: auth.sessionPhone(), purpose: 'reauth', onVerified: () => { try { ctx.syncMine(true); } catch (_) {} } });
        ctx.toast('본인확인이 만료됐어요. 문자 인증 한 번만 다시 해 주세요');
        return { ok: false, error: c };
      }
      if (manual) ctx.toast(c === 'network' || c === 'timeout' ? '인터넷 연결을 확인해 주세요' : '예약 상태를 불러오지 못했어요');
      return { ok: false, error: c || 'network' };
    });
    ctx._syncMineP = p;
    return p;
  },
  fontScale: currentFontScale,
  setFontScale() { return applyFontScale(); },
  onLeave(fn) { leaveHooks.push(fn); },
  /* v161 — 게이트·로그인 시트·서버 실데이터 도우미 */
  openAuth(opts) { return Gate.openAuth(ctx, opts); },
  openTutorial() { return Gate.openTutorial(ctx); },
  /* v170 — 로그아웃 뒤 기본 로그인 첫 화면(#entryGate) 표시 */
  showGate() { return Gate.showGate(); },
  resetGateSkip() { return Gate.resetGateSkip(); },
  refreshServer(force) {
    return live.refreshServerState(ctx).then((r) => { if (r && r.fresh) requestRender(); return r; }).catch(() => null);
  },
  serverRecords() { return (state.recordsCache && state.recordsCache.records) || []; },
  serverReviews() { return (live.live.reviews.items && live.live.reviews.items.length ? live.live.reviews.items : ((state.reviewsCache && state.reviewsCache.items) || [])); },
};

/* v175 — 왼쪽 패널 활성 단계 강조를 화면 전환과 같은 시점에 즉시 동기화한다 */
function syncStageSteps(name) {
  const step = STAGE_STEP[name] || '';
  document.querySelectorAll('#stageSteps .stage__step').forEach((s) => {
    const on = s.dataset.step === step;
    s.classList.toggle('is-on', on);
    if (on) s.setAttribute('aria-current', 'step'); else s.removeAttribute('aria-current');
  });
}
/* v229 — D-04/UX-10: 데스크톱 좌측 패널 — 모든 화면에 같던 고정 카피를 지금 화면에 맞는 간결하고 정직한 안내로 바꾼다 */
const STAGE_COPY_229 = {
  home: {
    eyebrow: '집으로 오는 재활',
    title: '병원 밖에서도,<br><em>재활은</em> 계속되니까요',
    lead: '집으로 오는 재활, 경력과 분야를 보고 선생님을 고르세요.',
    points: ['면허·경력 확인 후 공개', '지금은 상담과 예약 오픈 안내만 받아요', '방문 24시간 전 100% 환불'],
  },
  find: {
    eyebrow: '선생님 찾기',
    title: '분야와 지역으로<br><em>선생님</em>을 찾아보세요',
    lead: '확인된 선생님이 합류하면 여기에서 바로 보여 드려요.',
    points: ['분야 6가지 · 지역 선택', '확인 전에는 예시 프로필만 보여요', '맞는 분야가 없으면 소식 받기'],
  },
  detail: {
    eyebrow: '선생님 소개',
    title: '경력과 분야를<br><em>살펴보세요</em>',
    lead: '면허·경력 확인 정보와 방문 가능한 지역·요일을 볼 수 있어요.',
    points: ['공개 가격 그대로', '확인 전에는 예시 프로필', '합류하면 예약이 열려요'],
  },
  booking: {
    eyebrow: '예약',
    title: '예약 전에<br><em>내용</em>을 확인하세요',
    lead: '일정·주소·이용권을 확인하고 요청하면 상담팀이 이어서 도와드려요.',
    points: ['방문 24시간 전 100% 환불', '첫 방문 평가 무료', '결제 전에 최종 금액 확인'],
  },
  done: {
    eyebrow: '예약 요청 완료',
    title: '예약 요청을<br><em>남겼어요</em>',
    lead: '상담팀이 확인한 뒤 남겨주신 번호로 연락드려요.',
    points: ['확정 전까지 일정 변경 가능', '방문 24시간 전 100% 환불'],
  },
  records: {
    eyebrow: '관리',
    title: '방문 일정과<br><em>재활 기록</em>을 한곳에',
    lead: '예약된 방문·지난 기록·자가 측정을 날짜별로 확인하세요.',
    points: ['다음 방문과 일정 변경', '방문 기록·운동 일지', '가족과 기록 공유'],
  },
  consult: {
    eyebrow: '상담',
    title: '궁금한 점은<br><em>상담</em>으로 편하게',
    lead: '예약이 확정되면 담당 선생님과의 1:1 대화가 여기에 모여요.',
    points: ['담당 선생님 1:1 대화', '상담 신청·안내는 내 정보 고객센터', '긴급 상황은 119로 연락'],
  },
  chat: {
    eyebrow: '상담',
    title: '담당 선생님과<br><em>상담</em>을 이어가세요',
    lead: '예약이 확정되면 담당 선생님과 이 대화방에서 이야기할 수 있어요.',
    points: ['방문 전 궁금한 점 질문', '일정 변경은 관리 탭에서'],
  },
  my: {
    eyebrow: '마이',
    title: '내 재활과<br><em>설정</em>을 관리해요',
    lead: '예약·이용권·기록과 알림 같은 설정을 여기에서 바꿀 수 있어요.',
    points: ['내 정보·주소 관리', '알림·환불 정책 설정', '공지·약관·사업자 정보'],
  },
  settings: {
    eyebrow: '설정',
    title: '계정과<br><em>앱 정보</em>를 한곳에',
    lead: '계정/보안 · 알림/연락 · 약관/개인정보 · 앱 정보를 설정 화면에서 바꿀 수 있어요.',
    points: ['계정·보안', '알림·연락', '약관·앱 정보'],
  },
  apply: {
    eyebrow: '선생님 지원',
    title: '함께할<br><em>선생님</em>을 찾아요',
    lead: '회당 70,000원 고정 · 가능한 요일·시간·지역은 본인 선택 · 고양 전체 모집',
    points: ['회당 70,000원 고정', '보험은 활동 시작 전 회사 일괄 가입 예정', '고양 전체 모집'],
  },
};
function syncStageCopy(name) {
  const copy = STAGE_COPY_229[name] || STAGE_COPY_229.home;
  const set = (id, html) => { const el = document.getElementById(id); if (el) el.innerHTML = html; };
  set('stageEyebrow', copy.eyebrow);
  set('stageTitle', copy.title);
  set('stageLead', copy.lead);
  const ul = document.getElementById('stagePoints');
  if (ul) ul.innerHTML = copy.points.map((p) => `<li>${p}</li>`).join('');
}
function syncTabbar(name) {
  const activeTab = TAB_OF[name];
  const ti = TABS.indexOf(activeTab);
  tabbar.style.setProperty('--tab-i', String(ti < 0 ? 0 : ti));
  tabbar.classList.toggle('has-pill', ti >= 0);
  tabbar.querySelectorAll('.tab:not(.tab-plus)').forEach((t) => {
    const on = t.dataset.tab === activeTab;
    t.classList.toggle('is-active', on);
    t.setAttribute('aria-current', on ? 'page' : 'false');
  });
}

/* ---------- 라우터 ---------- */
function parseHash() {
  const raw = location.hash.replace(/^#\/?/, '');
  const path = raw.split('?')[0];
  const parts = path.split('/').filter(Boolean);
  let name = SCREENS[parts[0]] ? parts[0] : 'home';
  let param = parts[1] ? decodeURIComponent(parts[1]) : null;
  /* v214 — 맥락 없는 #/booking 딥링크는 '파트너 선생님 A' 기본값을 만들지 않고 선생님 목록으로 돌려보낸다 */
  if (name === 'booking' && !param) { name = 'find'; param = null; }
  return { name, param, sub: parts[2] ? decodeURIComponent(parts[2]) : null };
}

/* v229 — UX-10: 데스크톱 가로 스크롤(분야 탭·캐러셀·칩 줄) 휠→가로 스크롤 변환 + 넘침 힌트 상태 */
const HSCROLL_SEL_229 = '.tabline225, .chips244, .chips, .fchips223, .hscroll, .chat-quick, .sl-dates';
function scanHScroll229() {
  try {
    document.querySelectorAll(HSCROLL_SEL_229).forEach((el) => {
      if (!el.dataset.hsBound229) {
        el.dataset.hsBound229 = '1';
        el.addEventListener('scroll', () => paintHScroll229(el), { passive: true });
        if (typeof ResizeObserver !== 'undefined') { try { new ResizeObserver(() => paintHScroll229(el)).observe(el); } catch (_) {} }
      }
      paintHScroll229(el);
    });
  } catch (_) {}
}
function paintHScroll229(el) {
  const max = el.scrollWidth - el.clientWidth;
  const more = max > 2;
  el.classList.toggle('hs-over229', more);
  el.classList.toggle('hs-left229', more && el.scrollLeft > 2);
  el.classList.toggle('hs-right229', more && el.scrollLeft < max - 2);
}
try { if (typeof window !== 'undefined') window.__ttScanHScroll229 = scanHScroll229; } catch (_) {}
function bindWheel229() {
  if (typeof document === 'undefined') return;
  document.addEventListener('wheel', (e) => {
    if (e.ctrlKey) return;
    const el = e.target && e.target.closest ? e.target.closest(HSCROLL_SEL_229) : null;
    if (!el) return;
    const max = el.scrollWidth - el.clientWidth;
    if (max <= 1) return;
    /* 가로 휠은 브라우저 기본(가로 스크롤)에 맡기고, 세로 휠만 가로 스크롤로 바꾼다 */
    if (Math.abs(e.deltaY) < Math.abs(e.deltaX)) return;
    const unit = e.deltaMode === 1 ? 16 : (e.deltaMode === 2 ? el.clientWidth : 1);
    const dy = e.deltaY * unit;
    if (!dy) return;
    const next = Math.max(0, Math.min(max, el.scrollLeft + dy));
    if (Math.abs(next - el.scrollLeft) < 0.5) return;
    e.preventDefault();
    el.scrollLeft = next;
    paintHScroll229(el);
  }, { passive: false });
}

function render() {
  /* v162 런어웨이 가드 — 같은 wave(500ms) 안에 40회를 넘기면 마이크로태스크 폭주로 보고 끊는다 */
  const _now = Date.now();
  while (renderQueue.length && _now - renderQueue[0] > 500) renderQueue.shift();
  if (renderQueue.length >= 40) { renderGuarded += 1; return; }
  renderQueue.push(_now);
  renderCount += 1;
  leaveHooks.forEach((fn) => { try { fn(); } catch (_) {} });
  leaveHooks = [];
  const sameRoute = location.hash === lastHash;
  /* v167 — 화면이 바뀌면 이전 화면에서 띄운 토스트를 즉시 정리한다(잔류 0) */
  if (!sameRoute && toastHash !== null && toastHash !== location.hash) {
    clearTimeout(toastTimer);
    toastEl.classList.remove('is-show');
    toastEl.textContent = '';
    toastHash = null;
  }
  lastHash = location.hash;
  if (!sameRoute && sheets.isOpen()) sheets.closeSheet(true);

  /* v173 — 알 수 없는 해시 경로·없는 선생님 id 는 빈 화면 대신 홈으로 안전하게 돌려보낸다 */
  const rawPath0 = location.hash.replace(/^#\/?/, '').split('?')[0];
  const rawParts0 = rawPath0.split('/').filter(Boolean);
  let badHash = '';
  /* v217 — 서버 승인 선생님(live-*) 딥링크는 비동기 승인 목록 동기화가 끝날 때까지 판정을 보류한다
     (동기화 전에 '없는 선생님'으로 잘라 #/home 으로 보내던 버그 해소). */
  let livePending217 = false;
  if (rawParts0[0] && !SCREENS[rawParts0[0]]) badHash = '찾는 화면이 없어요. 홈으로 이동했어요.';
  else if ((rawParts0[0] === 'detail' || rawParts0[0] === 'booking') && rawParts0[1]) {
    let pid0 = rawParts0[1]; try { pid0 = decodeURIComponent(pid0); } catch (_) {}
    if (PARTNERS.some((p) => p.id === pid0)) { /* 있음 */ }
    else if (/^live-/.test(pid0) && !window.__ttPartnerSyncSettled) livePending217 = true;
    else badHash = '선생님 정보를 찾을 수 없어요. 홈으로 이동했어요.';
  }
  if (livePending217) {
    /* 승인 목록 동기화 완료(최대 4초)까지 현재 해시를 유지하고 로딩만 보여 준다 */
    lastHash = location.hash;
    currentName = rawParts0[0];
    app.dataset.screen = rawParts0[0];
    app.classList.toggle('no-tabbar', true);
    app.classList.toggle('has-actbar', true);
    tabbar.classList.remove('on');
    fixedEl.innerHTML = '';
    screenEl.innerHTML = '<div class="screen"><div class="topbar"><button class="iconbtn" type="button" data-act="back" aria-label="뒤로">' + icon('chev-left', { size: 23, stroke: 2 }) + '</button><h1 class="ttl">선생님 정보</h1></div><div class="pad" style="padding-top:40px;text-align:center"><p class="notice" id="liveSyncWait217">선생님 정보를 불러오는 중이에요…</p></div></div>';
    return;
  }
  if (badHash) {
    try { history.replaceState(null, '', location.pathname + location.search + '#/home'); } catch (_) {}
    setTimeout(() => { try { ctx.toast(badHash); } catch (_) {} }, 40);
  }
  /* v214 — 맥락 없는 #/booking 딥링크는 선생님 목록(#/find)으로 주소를 바꿔 돌려보낸다 */
  if (rawParts0[0] === 'booking' && !rawParts0[1]) {
    try { history.replaceState(null, '', location.pathname + location.search + '#/find'); } catch (_) {}
  }
  const { name, param, sub } = parseHash();
  /* v227 — 마이 맨 아래 '더 알아보기' 열림 상태는 마이를 벗어나면 초기화한다 */
  if (name !== 'my' && state._myMoreOpen227) state._myMoreOpen227 = '';
  const mod = SCREENS[name];
  currentName = name;
  /* v182 — 기록 딥링크: #/records/logs · #/records/schedule · #/records?tab=logs 로 들어오면 그 세그먼트를 연다 */
  if (name === 'records') {
    let qtab = '';
    try {
      const hraw = location.hash.replace(/^#\/?/, '');
      const qi = hraw.indexOf('?');
      if (qi >= 0) { const qp = new URLSearchParams(hraw.slice(qi + 1)); qtab = qp.get('tab') || qp.get('seg') || ''; }
    } catch (_) {}
    const wantSeg = (param === 'logs' || param === 'schedule') ? param : ((qtab === 'logs' || qtab === 'schedule') ? qtab : (sub === 'logs' ? 'logs' : ''));
    if (wantSeg) { state.manageTab = wantSeg; state._manageSegKeep = true; }
  }
  /* v185 — 찾기 검색어·필터는 다른 탭을 다녀와도 그대로 둔다(상세→뒤로와 같음). 초기화 버튼·검색어 X 로만 해제한다 */
  const prevName176 = prevScreenFor174;
  if (name === 'records' && prevName176 !== 'records' && prevName176 !== '') {
    state.recDate = store.isoToday();
    /* v238 — 관리 탭 재진입 시 상태 필터 칩은 기본(전체)으로 */
    state.manageBkFilter = 'all';
    state.manageLogFilter = 'all';
    /* v175 — 관리 탭 진입 기본 세그먼트는 '일정'. 다른 화면에서 지정한 세그먼트(_manageSegKeep)는 한 번만 유지한다 */
    if (state._manageSegKeep) state._manageSegKeep = false;
    else if (state.manageTab !== 'schedule') state.manageTab = 'schedule';
    ctx.save();
  }
  /* v185 — 찾기에서 다른 탭(홈·관리·상담·마이)을 다녀와도 입력한 검색어·지역·분야·필터 결과를 그대로 유지한다.
     (v174·v182 의 재진입 초기화 제거 — 해제는 찾기 화면의 '초기화' 버튼이나 검색창 X 로만) */
  if (name === 'find' && prevName176 !== 'find') {
    state._findFavKeep = false;
    state._findCondKeep = false;
  }
  /* 찾기 → 홈: 찾기에서 고른 '열린' 지역(전체 지역 포함)만 홈 지역 칩에 반영한다.
     오픈 전 지역은 예약 오픈 안내 신청 대상일 뿐 활성 지역(homeRegion)을 덮어쓰지 않는다(v176). */
  if (name === 'home' && prevName176 === 'find' && state.find && state.find.region && state.homeRegion !== state.find.region) {
    const rr176 = ctx.region(state.find.region);
    if (rr176 && rr176.status === 'open') { state.homeRegion = state.find.region; ctx.save(); }
  }
  /* v176 — 상담 맥락 오염 방지: 선생님 상세·예약의 '상담 문의하기'로 들어온 경우(_consultKeepTeacher)만
     teacherId 를 유지하고, 일반 상담팀 대화방으로 들어오면 이전 선생님 맥락을 비운다
     v180 — 가격 버튼에서 넘어온 상품 맥락(_consultKeepPlan)도 같은 기준으로 유지·비움 */
  if (name === 'consult' && prevName176 !== 'consult') {
    /* v246 — 상담 화면 뒤로가기 목적지: 바로 전 화면(경로 포함)을 기억한다(첫 진입·모르는 화면이면 홈)
       v250 — 담당 선생님 대화방(#/chat)에서 돌아온 경우에는 처음 상담 화면에 들어온 화면을 그대로 유지한다 */
    if (prevName176 !== 'chat') {
      consultOrigin246 = (prevName176 && SCREENS[prevName176] && currentRoute) ? currentRoute : 'home';
    } else if (!consultOrigin246) {
      consultOrigin246 = 'home';
    }
    /* v226 — 채팅 화면 첫 화면은 대화방 리스트 · 다른 화면의 '상담 문의'로 들어온 1회만 상담팀 방으로 연다 */
    const wantRoom226 = !!(state._consultKeepForm || state._consultKeepTeacher || state._consultKeepPlan || state._consultKeepQ || state._consultKeepField);
    if (state.consult) state.consult.room = wantRoom226 ? 'team' : '';
    if (state._consultKeepTeacher) state._consultKeepTeacher = false;
    else if (state.consult && state.consult.teacherId) { state.consult.teacherId = null; ctx.save(); }
    if (state._consultKeepPlan) state._consultKeepPlan = false;
    else if (state.consult && state.consult.planId) { state.consult.planId = ''; ctx.save(); }
    /* v235 — 찾기에서 고른 분야 맥락도 같은 기준으로 유지·비움 */
    if (state._consultKeepField) state._consultKeepField = false;
    else if (state.consult && state.consult.fieldCtx) { state.consult.fieldCtx = ''; ctx.save(); }
    /* v218 — 홈 CTA로 들어온 1회만 문의 폼을 펼친다(일반 상담팀 대화방 진입은 접힌 상태) */
    if (state._consultKeepForm) state._consultKeepForm = false;
    else if (state.consult && state.consult._formOpen211 != null) { state.consult._formOpen211 = null; ctx.save(); }
    /* v219 — '더 알려주실 내용(선택)'(#inqMore209)은 어떤 경로로 들어와도 기본 접힘(재진입·새로고침 포함) */
    if (state.consult && state.consult._moreOpen209 != null) { state.consult._moreOpen209 = null; ctx.save(); }
    /* v191 — 검색어 맥락(contextQ)은 상세의 '상담 문의하기'로 들어온 1회만 유지한다 */
    if (state._consultKeepQ) state._consultKeepQ = false;
    else if (state.consult && state.consult.contextQ) { state.consult.contextQ = ''; ctx.save(); }
    /* v198 — FAQ 검색어·분류는 다른 화면에 다녀오면 비운다(재진입 시 이전 검색어 잔존 해소) */
    if (state.find && state.find.faqQ) { state.find.faqQ = ''; ctx.save(); }
    if (state.faqCat && state.faqCat !== '전체') { state.faqCat = '전체'; ctx.save(); }
  }
  prevScreenFor174 = name;

  if (name === 'booking' && param) {
    /* v165 — 새로고침·로그인 복귀로 되살린 작성 중 예약(같은 선생님)은 단계·날짜·동의를 그대로 이어간다 */
    const kept = !!state._bookingRestored && state.booking.partnerId === param;
    state._bookingRestored = false;
    if (!kept && (!sameRoute || state.booking.partnerId !== param)) {
      state.booking.partnerId = param;
      state.booking.step = 1;
      state.booking.agree = false;
    }
  } else {
    state._bookingRestored = false;
  }
  if (name === 'consult' && sub === 'inquiry') {
    /* 상담 문의 딥링크는 화면만 연다 — 특정 선생님 맥락은 '상담 문의하기'를 누를 때만 설정한다(v176) */
  }

  fixedEl.innerHTML = '';
  app.dataset.screen = name;
  app.dataset.reservationStatus = state.reservation.status;
  app.classList.toggle('no-tabbar', STACK.has(name));
  app.classList.toggle('has-actbar', name === 'detail' || name === 'booking' || name === 'chat');

  tabbar.classList.toggle('on', !STACK.has(name));
  syncTabbar(name);

  syncStageSteps(name);
  syncStageCopy(name);

  document.title = mod.title || '똑똑쌤';

  screenEl.innerHTML = '';
  const host = document.createElement('div');
  host.className = 'screen';
  host.dataset.screen = name;
  host.innerHTML = mod.html(ctx, param);
  screenEl.appendChild(host);
  /* v218 — 화면 전환 220ms rise · 스크린리더에 새 화면 이름 알림 */
  const fromNameM = prevNameForMotion;
  prevNameForMotion = name;
  if (fromNameM && fromNameM !== name && !REDUCE.matches) {
    const aI = TABS.indexOf(TAB_OF[fromNameM]), bI = TABS.indexOf(TAB_OF[name]);
    const backM = (aI >= 0 && bI >= 0 && bI < aI);
    const clsM = backM ? 'm-enter-back' : 'm-enter';
    screenEl.classList.remove('m-enter', 'm-enter-back');
    void screenEl.offsetWidth;
    screenEl.classList.add(clsM);
    screenEl.addEventListener('animationend', () => screenEl.classList.remove(clsM), { once: true });
  }
  if (fromNameM && fromNameM !== name) {
    const srEl = document.getElementById('srScreen');
    if (srEl) srEl.textContent = (mod.title || '똑똑쌤') + ' 화면';
  }
  scrollEl.scrollTop = 0;
  /* v176 — 화면(탭)이 바뀌면 상단(scrollTop=0)부터 시작하는 것을 레이아웃 뒤 한 번 더 보정한다.
     anchor 이동(pendingAnchor)이나 같은 화면 재렌더(스크롤 유지)는 건드리지 않는다. */
  if (!sameRoute && !pendingAnchor) {
    requestAnimationFrame(() => { if (!pendingAnchor) { try { scrollEl.scrollTop = 0; } catch (_) {} } });
  }

  currentRoute = param ? `${name}/${param}` : name;
  mod.mount?.(host, ctx, param);
  syncDetailsLabels232(host);
  requestAnimationFrame(scanHScroll229);

  if (pendingAnchor) {
    const anchor = pendingAnchor;
    pendingAnchor = null;
    anchorHold = { id: anchor, at: Date.now() };
    requestAnimationFrame(() => {
      const target = document.getElementById(anchor);
      if (target) target.scrollIntoView({ block: 'start' });
    });
  } else if (sameRoute && anchorHold && Date.now() - anchorHold.at < 1500) {
    const anchor = anchorHold.id;
    requestAnimationFrame(() => {
      const target = document.getElementById(anchor);
      if (target) target.scrollIntoView({ block: 'start' });
      else anchorHold = null;
    });
  } else if (sameRoute) {
    anchorHold = null;
  }
}

/* ---------- 탭바 클릭 ---------- */
tabbar.addEventListener('click', (e) => {
  /* v231 — 중앙 '＋ 시작' 허브: 열려 있으면 닫기(토글), 아니면 시작 시트를 연다 */
  const plus = e.target.closest('.tab-plus');
  if (plus) {
    /* v241 — 시트 딤이 탭바를 덮어 열린 허브에서 #tabStart 재탭은 도달 불가였다. 허브는 딤·X·Esc 로만 닫는다 */
    if (sheets.isOpen()) sheets.closeSheet(true);
    if (typeof sheets.openStartHub231 === 'function') sheets.openStartHub231(ctx);
    return;
  }
  const t = e.target.closest('.tab');
  if (!t) return;
  const tab = t.dataset.tab;
  if (TAB_OF[currentName] === tab && currentName !== 'detail') {
    scrollEl.scrollTo({ top: 0, behavior: REDUCE.matches ? 'auto' : 'smooth' });
    return;
  }
  stack = [];
  ctx.go(tab);
});

/* v231 — 상단 헤더 채팅 아이콘(전 탭 화면): 채팅 화면을 대신하는 항상 보이는 입구.
   상담 화면(리스트)에서 다시 누르면 대화방에서 리스트로 돌아온다. */
function openChatTop() {
  if (currentName === 'consult') {
    if (state.consult && state.consult.room) { state.consult.room = ''; ctx.save(); ctx.rerender(); }
    else scrollEl.scrollTo({ top: 0, behavior: REDUCE.matches ? 'auto' : 'smooth' });
    return;
  }
  /* v231 — 상단 채팅 아이콘은 항상 대화방 리스트로 들어간다(지난 상담 폼·방 맥락 플래그 정리) */
  state._consultKeepForm = false; state._consultKeepTeacher = false; state._consultKeepPlan = false; state._consultKeepQ = false; state._consultKeepField = false;
  if (state.consult) state.consult.room = '';
  stack = [];
  ctx.go('consult');
}
document.addEventListener('click', (e) => {
  const b = e.target && e.target.closest ? e.target.closest('[data-act="chatTop"]') : null;
  if (!b) return;
  openChatTop();
});

/* v174 — 데스크톱 왼쪽 패널 단계 타일: 누르면 해당 화면으로 이동 */
document.getElementById('stageSteps')?.addEventListener('click', (e) => {
  const s = e.target.closest('[data-step]');
  if (!s) return;
  const step = s.dataset.step;
  if (step === 'booking') ctx.bookOrConsult('eval');
  else if (['home', 'find', 'records', 'consult', 'my'].includes(step)) ctx.go(step);
});

/* v229 — UX-10: 가로 스크롤 영역 마우스 휠 지원 + 넘침 힌트 */
bindWheel229();
window.addEventListener('load', () => { setTimeout(scanHScroll229, 60); setTimeout(scanHScroll229, 700); });
scanHScroll229();

/* ---------- 키보드 ---------- */
document.addEventListener('keydown', (e) => {
  if (e.key !== 'Escape') return;
  /* v185 — 로그인 시트(#authSheet)도 Esc 로 닫는다(다른 시트보다 위에 떠 있으므로 먼저 처리) */
  if (Gate.authState().open) { Gate.closeAuth(); e.preventDefault(); return; }
  /* v176 — Esc는 열린 시트만 닫는다. 시작 게이트(#entryGate)만 열려 있을 때는 게이트를 닫지 않는다 */
  if (sheets.isOpen()) { sheets.closeSheet(); e.preventDefault(); return; }
  const gate = document.getElementById('entryGate');
  if (gate && !gate.hidden) { e.preventDefault(); e.stopPropagation(); }
});

/* ---------- 상태 불러오기/저장 (기기에 실제 저장 · 새로고침 유지) ---------- */
function loadSaved() {
  const s = store.loadV3State();
  if (!s) return;
  try {
    if (Array.isArray(s.favs)) state.favs = new Set(s.favs);
    if (s.homeRegion) state.homeRegion = s.homeRegion;
    if (typeof s.homeCond === 'string') state.homeCond = s.homeCond;
    if (s.find && typeof s.find === 'object') state.find = Object.assign(state.find, s.find);
    if (s.reservation && RESERVATION_STATUS[s.reservation.status]) state.reservation = Object.assign(state.reservation, s.reservation);
    if (Array.isArray(s.bookings)) state.bookings = s.bookings;
    if (Array.isArray(s.passes)) state.passes = s.passes;
    state.points = Number(s.points) || 0;
    state.evalUsed = !!s.evalUsed;
    if (s.chat && Array.isArray(s.chat.messages)) state.chat = { messages: s.chat.messages };
    if (s.tools) state.tools = Object.assign(state.tools, s.tools);
    if (s.consult) state.consult = Object.assign(state.consult, s.consult);
    /* v219 — 예전(v218 이하) 저장값에 남은 _moreOpen209 를 지워 선택 항목은 항상 접힌 상태로 시작한다 */
    if (state.consult) state.consult._moreOpen209 = null;
    if (Array.isArray(s.regionNotice)) state.regionNotice = s.regionNotice;
    if (Array.isArray(s.teacherNotice)) state.teacherNotice = s.teacherNotice;
    if (s.profileName) state.profileName = s.profileName;
    if (s.profile && typeof s.profile === 'object') state.profile = Object.assign(state.profile, s.profile);
    if (Array.isArray(s.addresses)) state.addresses = s.addresses;
    if (s.notifPrefs && typeof s.notifPrefs === 'object') state.notifPrefs = Object.assign(state.notifPrefs, s.notifPrefs);
    if (Array.isArray(s.consents)) state.consents = s.consents;
    if (s.recordsCache && typeof s.recordsCache === 'object') state.recordsCache = s.recordsCache;
    if (s.reviewsCache && typeof s.reviewsCache === 'object') state.reviewsCache = s.reviewsCache;
    if (s.pointsLedger && typeof s.pointsLedger === 'object') state.pointsLedger = s.pointsLedger;
    state.tutorialSeen = !!s.tutorialSeen;
    if (Array.isArray(s.recentSearch)) state.recentSearch = s.recentSearch;
    if (Array.isArray(s.coupons)) state.coupons = s.coupons;
    if (Array.isArray(s.cards)) state.cards = s.cards;
    if (s.draft && typeof s.draft === 'object') state.draft = s.draft;
    if (Array.isArray(s.visitTrack)) state.visitTrack = s.visitTrack;
    /* v170 — 날짜별 몸 상태 기록·보고 있던 날짜 복원 */
    if (s.selfLogs && typeof s.selfLogs === 'object') state.selfLogs = s.selfLogs;
    if (typeof s.recDate === 'string') state.recDate = s.recDate;
    /* v175 — 관리 탭 세그먼트(일정 | 기록) 복원 */
    if (s.manageTab === 'logs' || s.manageTab === 'schedule') state.manageTab = s.manageTab;
    /* v177 — 관리 > 일정 월간 달력에서 보던 달·고른 날짜 복원 */
    if (/^\d{4}-(0[1-9]|1[0-2])$/.test(String(s.manageCal || ''))) state.manageCal = s.manageCal;
    if (/^\d{4}-\d{2}-\d{2}$/.test(String(s.manageCalDate || ''))) state.manageCalDate = s.manageCalDate; else if (s.manageCalDate === '') state.manageCalDate = '';
    /* v174 — 전자 동의서 확인 상태는 로그인 세션이 있을 때만 복원한다(게스트 기본 동의 = 미동의) */
    if (s.consentSheet && typeof s.consentSheet === 'object' && auth.sessionToken()) state.consentSheet = s.consentSheet;
    if (s.bookmark && typeof s.bookmark === 'object') state.bookmark = s.bookmark;
    if (Array.isArray(s.callbacks)) state.callbacks = s.callbacks;
    if (!auth.sessionToken()) {
      /* v180 — 비로그인(게스트)으로 열면 이전 세션의 상담 폼 값·문의 완료·전화 요청·최근 검색을 화면에 올리지 않는다
         v217 — 단, 게스트가 직접 입력해 초안 저장(_draftSavedAt)한 상담 폼은 새로고침해도 유지한다(QA-05) */
      const guestDraft217 = !!(state.consult && state.consult._draftSavedAt && (state.consult.name || state.consult.phone || state.consult.body));
      if (!guestDraft217) state.consult = Object.assign({}, state.consult, { teacherId: null, planId: '', done: false, lastId: '', name: '', phone: '', body: '', type: '첫 방문 평가', time: '아무 때나 괜찮아요', agree: false, part: '', phase: '', doctorNote: '', doctorMemo: '', goal: '', contextQ: '', proxy: false, relation: '', targetName: '', targetAge: '', targetRegion: '', proxyConsent: false, surgeryKind: '', sensitiveConsent: false });
      else state.consult = Object.assign({}, state.consult, { done: false, lastId: '' });
      state.callbacks = [];
      state.recentSearch = [];
    }
    /* v242 — 선생님 지원서 초안 복원 */
    if (s.apply && typeof s.apply === 'object') state.apply = Object.assign({ step: 'intro', busy: false, error: '', appId: '' }, s.apply, { busy: false });
    /* v165 — 작성 중이던 예약(상품·단계·날짜·시간) 복원 */
    if (s.booking && typeof s.booking === 'object') {
      const bk = Object.assign(freshBooking(), s.booking);
      bk.step = bk.step === 2 ? 2 : 1;
      bk.product = ['eval', 'once', 'pack', 'pass'].includes(bk.product) ? bk.product : 'eval';
      bk.partnerId = (PARTNERS.some((p) => p.id === bk.partnerId) || /^live-/.test(String(bk.partnerId || ''))) ? bk.partnerId : 'A';
      bk.agree = false; /* v174 — 동의 체크는 새로고침·재방문 때도 항상 미동의로 시작한다 */
      state.booking = bk;
      state._bookingRestored = true;
    }
  } catch (_) {}
}

/* ---------- 토스 결제 복귀 처리 (?payment=success|fail) ---------- */
function cleanPayQuery() {
  try {
    const keep = location.hash || '#/home';
    history.replaceState(null, '', location.pathname + keep);
  } catch (_) {}
}

function restoreBookingFromPending(p) {
  if (!p) return;
  /* v173 — 쿠폰·증상·안심 옵션까지 복원하고, 동의(agree)는 결제 복귀 시 항상 미동의(false)로 되돌린다 */
  state.booking = {
    step: 2, partnerId: p.partnerId || 'A', product: p.planId || 'once',
    dateIso: p.dateIso || '', time: p.time || '',
    name: p.name || '', phone: p.phone || '', addr: p.addr || '', memo: p.memo || '',
    couponId: p.couponId || '', symptoms: Array.isArray(p.symptoms) ? p.symptoms.slice() : [], safe: Object.assign({}, p.safe || {}),
    pay: '토스페이먼츠', agree: false,
  };
  /* v235 — 비동기 승인 실패(confirm) 뒤에도 라우터가 1단계로 되돌리지 않게 복원 표시 */
  state._bookingRestored = true;
}

/* v173 — 토스 결제창에서 결제하지 않고 뒤로가기·앱 복귀로 돌아온 경우(유효 30분 안의 pending 주문):
   결제를 취소한 것으로 보고 동의 false · 쿠폰/상품 복원 · 중복 결제 방지를 위해 pending 주문을 비운다. */
/* v235 — 결제 실패·취소·뒤로가기 복귀는 맥락 없는 '#/booking'(v214 에서 #/find 로 우회)이 아니라
   복원한 예약의 선생님 id 가 붙은 '#/booking/{partnerId}' 로 보내야 예약 2단계와 안내가 그대로 보인다. */
function bookingHashOf(p) {
  const pid = String((p && p.partnerId) || (state.booking && state.booking.partnerId) || '');
  return pid ? `#/booking/${encodeURIComponent(pid)}` : '#/booking';
}
function handlePayBack() {
  if (new URLSearchParams(location.search).get('payment')) return false;
  const pending = store.loadPendingPay();
  if (!pending) return false;
  const fresh = pending.at && (Date.now() - Number(pending.at) < 30 * 60 * 1000);
  store.clearPendingPay();
  if (!fresh) return false;
  restoreBookingFromPending(pending);
  if (pending.confirming) {
    /* 승인 확인 도중 새로고침·복귀 — 결과를 단정하지 않고 확인 안내를 남긴다 */
    state.payReturn = { type: 'timeout', code: 'timeout', message: '결제가 아직 확인되지 않았어요. 결제가 완료됐다면 예약 내역을 확인하거나 카카오 채널로 문의해 주세요.', orderId: pending.orderId || '' };
  } else {
    state.payReturn = { type: 'fail', code: '', message: '결제를 취소했어요. 다시 시도할 수 있어요.' };
  }
  ctx.save();
  const backHash = bookingHashOf(pending);
  if (location.hash === backHash) render();
  else location.hash = backHash;
  setTimeout(() => ctx.toast((state.payReturn && state.payReturn.message) || '결제를 취소했어요. 다시 시도할 수 있어요'), 60);
  return true;
}

function handlePayReturn() {
  const ps = new URLSearchParams(location.search);
  const res = ps.get('payment');
  if (res !== 'success' && res !== 'fail') return false;
  const paymentKey = ps.get('paymentKey') || '';
  const orderId = ps.get('orderId') || '';
  const amount = Number(ps.get('amount') || 0);
  const code = ps.get('code') || '';
  const message = ps.get('message') || '';
  cleanPayQuery();

  const pending = store.loadPendingPay();
  if (!pending || (orderId && pending.orderId && String(orderId) !== String(pending.orderId))) {
    state.payReturn = { type: 'stale', title: '결제 요청 정보를 찾지 못했어요.', body: '결제가 완료됐다면 예약 내역을 확인하거나 카카오 채널로 문의해 주세요.' };
    location.hash = '#/done';
    return true;
  }
  if (res === 'fail') {
    store.clearPendingPay();
    restoreBookingFromPending(pending);
    state.payReturn = { type: 'fail', code, message: code ? `${message || '결제가 취소되었거나 실패했어요.'} (${code})` : (message || '결제가 취소되었거나 실패했어요.') };
    location.hash = bookingHashOf(pending);
    setTimeout(() => ctx.toast('결제가 취소되었어요. 다시 시도할 수 있어요.'), 60);
    return true;
  }
  if (!paymentKey || !orderId || !(amount > 0) || Number(pending.amount) !== amount) {
    store.clearPendingPay();
    restoreBookingFromPending(pending);
    state.payReturn = { type: 'mismatch', code: 'amount_mismatch', message: `결제 요청 금액과 돌아온 금액이 달라 확정하지 않았어요. (요청 ${Number(pending.amount || 0).toLocaleString('ko-KR')}원 · 돌아온 금액 ${amount.toLocaleString('ko-KR')}원)` };
    location.hash = bookingHashOf(pending);
    return true;
  }

  // 승인 확인 — 서버(/api/pay/confirm)가 토스에 승인 요청 후 예약 행까지 만든다.
  state.payReturn = { type: 'confirming', orderId };
  app.dataset.payPhase = 'confirming';
  try { const c0 = store.loadPendingPay(); if (c0 && String(c0.orderId) === String(orderId)) { c0.confirming = true; store.savePendingPay(c0); } } catch (_) {}
  pay.PAY.confirm({ paymentKey, orderId, amount }).then((r) => {
    if (!r || r.ok !== true || r.status !== 'DONE') { const e = new Error('toss_error'); e.code = 'toss_error'; throw e; }
    const paidAmount = Number(r.amount) || amount;
    const booking = store.makeBooking({
      id: pending.localNo || orderId, orderId, serverId: r.intakeId || '',
      status: 'requested', partnerId: pending.partnerId || 'A', planId: pending.planId || 'once',
      dateIso: pending.dateIso, time: pending.time, name: pending.name, phone: pending.phone,
      addr: pending.addr, memo: pending.memo, pay: '토스페이먼츠', amount: paidAmount,
      paymentStatus: 'paid', receiptUrl: r.receiptUrl || '', method: r.method || '', approvedAt: r.approvedAt || '',
    });
    store.upsertBooking(state, booking);
    state.reservation = Object.assign({}, booking);
    store.addPass(state, pending.passId, orderId, paidAmount);
    try {
      const cs = state.consents || (state.consents = []);
      cs.unshift({ id: 'cs-' + Date.now(), kind: 'booking', at: new Date().toISOString(), bookingId: booking.id, orderId, refundPolicy: true });
      state.consents = cs.slice(0, 30);
      state.draft = null;
    } catch (_) {}
    state.booking = freshBooking();
    state.payReturn = null;
    store.clearPendingPay();
    ctx.save();
    app.dataset.payPhase = 'done';
    location.hash = '#/done';
    setTimeout(() => ctx.toast('결제가 완료되고 예약 요청을 보냈어요'), 80);
    if (auth.sessionToken()) setTimeout(() => ctx.refreshServer(true), 600);
  }).catch((err) => {
    const e = err || {};
    const c = String(e.code || '');
    store.clearPendingPay();
    restoreBookingFromPending(pending);
    /* v173 — 토스가 준 세부 코드(body.code)가 있으면 그에 맞는 안내를 쓴다 */
    const tossCode = (e.body && e.body.code) ? String(e.body.code) : '';
    const msg = (c === 'toss_error' && tossCode) ? pay.tossPayErr(tossCode) : pay.payErrorText(e);
    state.payReturn = { type: c === 'amount_mismatch' ? 'mismatch' : (c === 'toss_timeout' || c === 'timeout' || c === 'confirm_timeout' || c === 'network' ? 'timeout' : 'confirm_failed'), code: c, message: msg, orderId };
    app.dataset.payPhase = 'confirm_failed';
    location.hash = bookingHashOf(pending);
    ctx.save();
    setTimeout(() => ctx.toast(state.payReturn.message), 80);
  });
  return true;
}

/* ---------- 시작 ---------- */
loadSaved();
applyFontScale(currentFontScale());
window.addEventListener('hashchange', render);
if (!location.hash) history.replaceState(null, '', '#/home');
window.addEventListener('popstate', () => {
  /* v185 — 로그인 시트가 열린 채로 뒤로가기: 뒤 화면(마이→찾기 등)으로 넘어가지 않고 시트만 먼저 닫는다 */
  if (Gate.handleAuthPopstate()) return;
  /* v207 — 일반 시트(지역·약관·필터 등)도 뒤로가기 1회로 시트만 닫고 현재 탭을 유지한다 */
  if (sheets.handleSheetPopstate && sheets.handleSheetPopstate()) return;
  setTimeout(render, 0);
});
Gate.initGate(ctx);
render();
const kakaoBoot = Gate.handleKakaoRedirect(ctx);
/* v198 — 스플래시가 완전히 사라진 뒤 게이트를 연다(겹침 0) */
const introPlayed = Gate.runIntro(() => { if (!kakaoBoot) Gate.maybeShowGate(ctx); });
if (!kakaoBoot && !introPlayed) Gate.maybeShowGate(ctx);
const payHandled = handlePayReturn();
if (payHandled && !location.hash) location.hash = '#/home';
if (!payHandled) handlePayBack();
/* 토스 결제창을 갔다가 브라우저 뒤로가기로 돌아온 경우(bfcache 복원) — 동의·쿠폰 복원을 한 번 더 확인한다 */
window.addEventListener('pageshow', (ev) => { if (ev && ev.persisted) { try { handlePayBack(); } catch (_) {} } });
// 로그인 세션이 있으면 내 예약 상태를 서버와 맞춘다 (조용히) + 후기·기록·포인트 최신화
// v162 — 300ms(타이머)·400ms(load) 중복 호출을 한 번만 실행하도록 가드(이전에는 syncMine·refreshServer 가 두 번 나갔다)
let bootSyncStarted = false;
function bootServerSync() {
  if (bootSyncStarted) return;
  bootSyncStarted = true;
  ctx.syncMine(false);
  ctx.refreshServer();
}
/* v210 — 승인된 파트너 목록을 서버에서 읽어 찾기·홈 목록에 반영(실패·빈 응답이면 기존 시드 유지)
   v217 — 동기화 완료(성공·실패·4.5초 타임아웃) 뒤 live-* 딥링크를 다시 판정하도록 requestRender 한다 */
try {
  refreshApprovedPartners().then(() => { try { window.__ttPartnerSyncSettled = true; } catch (_) {} requestRender(); }).catch(() => { try { window.__ttPartnerSyncSettled = true; } catch (_) {} requestRender(); });
  setTimeout(() => { if (!window.__ttPartnerSyncSettled) { try { window.__ttPartnerSyncSettled = true; } catch (_) {} requestRender(); } }, 4500);
} catch (_) { try { window.__ttPartnerSyncSettled = true; } catch (_) {} }
window.__ttPartnerSync = {
  refresh: () => refreshApprovedPartners().then((n) => { try { window.__ttPartnerSyncSettled = true; } catch (_) {} if (n > 0) requestRender(); return n; }),
  apply: (list) => { const n = applyApprovedPartners(list); try { window.__ttPartnerSyncSettled = true; } catch (_) {} if (n > 0 || (Array.isArray(list) && !list.length)) requestRender(); return n; },
  approved: () => PARTNERS.filter((p) => String(p.id || '').indexOf('live-') === 0).map((p) => ({ id: p.id, serverId: p.serverId, name: p.name, field: p.field, areas: p.areas.slice(), days: p.days.slice() })),
  base: 'https://49-247-132-133.sslip.io',
};
if (auth.sessionToken() && auth.sessionPhone()) setTimeout(bootServerSync, 300);
else setTimeout(() => { live.loadReviews(ctx, false).then((d) => { if (d && d.ok && !d.cached && !d.loading) requestRender(); }).catch(() => {}); }, 350);
if (!state.tutorialSeen && ctx.user().loggedIn && !kakaoBoot && !Gate.gateSkipped()) setTimeout(() => { try { ctx.openTutorial(); } catch (_) {} }, 700);
window.addEventListener('load', () => { if (auth.sessionToken()) setTimeout(bootServerSync, 400); });

// 바깥(검증·선생님/관리자 연동)에서 읽을 수 있는 상태 조회 창구
window.__ttokttok = {
  state,
  reservationStatus: () => state.reservation.status,
  statusLabels: Object.fromEntries(Object.values(RESERVATION_STATUS).map((s) => [s.id, s.label])),
  syncMine: (m) => ctx.syncMine(m),
  user: () => ctx.user(),
  isAdmin: () => auth.isAdmin(),
  payConfig: pay.TT_PAY_CONFIG,
  payIsLive: pay.payIsLive,
  allowedPass: pay.payAllowedPass,
  apiBase: 'https://49-247-132-133.sslip.io',
  opsUrl: 'ops.html?v=255',
  version: 'v255',
  brand: BRAND,
  /* v222 QA — 예약 개방(bookable) 라우팅 메모리 검증용 정책 참조(기본 insuranceActive=false 고정) */
  policy: POLICY,
  partnerSync: () => window.__ttPartnerSync.refresh(),
  /* v162 QA 계기판 — 렌더 폭주 검증용 */
  renderStats: () => ({ count: renderCount, guarded: renderGuarded, wave: renderQueue.length }),
  /* v215 — Visit selector(다음 방문·오늘 방문·알림 파생) 조회 창구 */
  visits: () => { const l = store.visitLedger215(state); try { window.__ttVisits215 = l; } catch (_) {} return l; },
  visitNotifs: (prefs) => store.visitNotifs215(state, prefs || state.notifPrefs),
  /* v161 QA·검증용 창구 */
  gate: { show: () => Gate.showGate(), hide: () => Gate.hideGate(true), open: () => Gate.maybeShowGate(ctx),
    authOpen: (opts) => Gate.openAuth(ctx, opts || {}), authState: () => Gate.authState(), tutorial: () => Gate.openTutorial(ctx) },
  live,
  refreshServer: (f) => ctx.refreshServer(f),
};


/* ==========================================================================
   v218 — 웹뷰 셸: iOS Safari :active 부트스트랩 · visualViewport 키보드 인셋
   ========================================================================== */
document.addEventListener('touchstart', () => {}, { passive: true });

(function bindKeyboardInset() {
  var KB_MIN = 60, raf = 0;
  var root = document.documentElement;
  if (!root) return;
  function apply() {
    var vv = window.visualViewport;
    var inset = vv ? Math.max(0, Math.round(window.innerHeight - vv.height - vv.offsetTop)) : 0;
    var kb = inset >= KB_MIN ? inset : 0;
    root.style.setProperty('--kb-inset', kb + 'px');
    root.classList.toggle('kb-open', kb > 0);
    try { window.__ttKeyboardInset = kb; } catch (_) {}
    if (!kb) return;
    setTimeout(function () {
      var a = document.activeElement; if (!a || !a.closest) return;
      var sc = a.closest('.auth-body, .sheet-body, .app__scroll'); if (!sc) return;
      var r = a.getBoundingClientRect(), b = sc.getBoundingClientRect();
      if (r.bottom > b.bottom - 14) {
        var d = (r.bottom - b.bottom) + Math.min(120, Math.max(24, b.height * 0.28));
        try { sc.scrollTo({ top: sc.scrollTop + d, behavior: REDUCE.matches ? 'auto' : 'smooth' }); } catch (e) { sc.scrollTop += d; }
      }
    }, 90);
  }
  function on() { cancelAnimationFrame(raf); raf = requestAnimationFrame(apply); }
  if (window.visualViewport) { visualViewport.addEventListener('resize', on); visualViewport.addEventListener('scroll', on); }
  window.addEventListener('orientationchange', function () { setTimeout(apply, 300); });
  document.addEventListener('focusin', function () { setTimeout(on, 250); });
  document.addEventListener('focusout', function () { setTimeout(on, 100); });
  apply();
})();

/* ==========================================================================
   v221 — 접힘(details) 아코디언 개폐 모션: #homeMoreAll220 · #homePriceRules219 · #homeLegal219 · #inqMore209 · FAQ
   높이 240ms ease-out(Web Animations) · prefers-reduced-motion 이면 즉시(네이티브 토글 유지)
   ========================================================================== */
(function bindDetailsMotion221() {
  if (typeof document === 'undefined') return;
  var DUR = 240, EASE = 'cubic-bezier(0.16, 1, 0.3, 1)';
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var s = e.target && e.target.closest ? e.target.closest('details > summary') : null;
    if (!s) return;
    var d = s.parentElement;
    if (!d || d.tagName !== 'DETAILS') return;
    /* 감속 모드·미지원(jsdom 등)은 네이티브 즉시 개폐 */
    if (REDUCE.matches || typeof d.animate !== 'function') return;
    var sh = s.getBoundingClientRect().height;
    if (!sh) return; /* 숨김 details(FAQ 필터 등)는 네이티브 그대로 */
    var wasOpen = !!d.open;
    var from = d.getBoundingClientRect().height;
    e.preventDefault();
    try {
      if (!wasOpen) {
        d.open = true;
        var to = Math.max(d.scrollHeight, sh);
        d.style.overflow = 'hidden';
        var a = d.animate(
          [{ height: sh + 'px', overflow: 'hidden' }, { height: to + 'px', overflow: 'hidden' }],
          { duration: DUR, easing: EASE });
        var clear = function () { try { d.style.overflow = ''; } catch (_) {} };
        a.onfinish = clear; a.oncancel = clear;
      } else {
        d.style.overflow = 'hidden';
        var a2 = d.animate(
          [{ height: from + 'px', overflow: 'hidden' }, { height: sh + 'px', overflow: 'hidden' }],
          { duration: DUR, easing: EASE });
        var done = function () { try { d.open = false; d.style.overflow = ''; } catch (_) {} };
        a2.onfinish = done; a2.oncancel = done;
      }
    } catch (_) {
      try { d.style.overflow = ''; d.open = !wasOpen; } catch (_e) {}
    }
  }, false);
})();

/* ==========================================================================
   v232 — <details> 아코디언 상태 라벨: 열리면 '접기 −', 닫히면 '펼치기 +'
   (기존에는 열어도 '펼치기 +' 그대로 — 감사 패널 B U-6)
   ========================================================================== */
function syncDetailsLabels232(root) {
  try {
    (root || document).querySelectorAll('details > summary > em').forEach((em) => {
      const d = em.parentElement && em.parentElement.parentElement;
      if (!d || d.tagName !== 'DETAILS') return;
      const next = d.open ? '접기 −' : '펼치기 +';
      if (em.textContent !== next) em.textContent = next;
    });
  } catch (_) {}
}
document.addEventListener('toggle', (e) => {
  const d = e.target;
  if (!d || d.tagName !== 'DETAILS') return;
  const em = d.querySelector(':scope > summary > em');
  if (em) em.textContent = d.open ? '접기 −' : '펼치기 +';
}, true);

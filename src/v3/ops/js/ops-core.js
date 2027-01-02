/* ==========================================================================
   똑똑쌤 v257 — 운영 콘솔(ops.html) 코어: 상태 · 저장소 · 중계 서버 연동 · 공통 UI
   · 세션 키(환자 앱과 같은 출처에서 공유): ttokttok_auth_session_v1 · ttokttok_signup_v1 · ttokttok_admin_session_v1
   · 중계 서버(relay v2.12): https://49-247-132-133.sslip.io
   · 관리자 인증: X-Admin-Token (OTP 응답의 admin_token · /api/otp/send · /api/otp/verify)
   · 실데이터만 표시한다 — 응답이 없거나 실패하면 0 · 미연결 · 준비 중으로 정직하게 적는다(가짜 숫자 금지).
   ========================================================================== */
(function () {
  'use strict';
  var W = window, D = document;

  var API = 'https://49-247-132-133.sslip.io';
  var KEYS = {
    auth: 'ttokttok_auth_session_v1',
    admin: 'ttokttok_admin_session_v1',
    signup: 'ttokttok_signup_v1',
    kakao: 'ttokttok_kakao_v1',
    audit: 'ttokttok_ops_audit_v253'
  };
  var TRUST_SEC = 30 * 24 * 3600;
  var VERSION = 'v257';

  var OPS = W.OPS = {
    version: VERSION,
    API: API,
    KEYS: KEYS,
    isDemo: function () { return !!W.__TT_DEMO156__; }
  };

  OPS.state = {
    route: 'admin',          /* admin | tp-home */
    tab: 'today',            /* today | assign | consult | pay | more */
    sub: '',                 /* '' | teacher | region | reviews | notice | metrics | templates | staff | ledger | tools | settings */
    segAssign: 'all',        /* all | wait | done */
    segPay: 'all',           /* all | done | canceled */
    segReviews: 'wait',
    sessionExpired: false,
    gateNotice: '',
    intake: { loaded: false, loading: false, error: '', items: [], at: 0, promise: null },
    orders: { loaded: false, loading: false, error: '', items: [], total: null, at: 0, promise: null },
    staff: { loaded: false, loading: false, error: '', owner: null, items: [], summary: null, promise: null },
    teachers: { loaded: false, loading: false, error: '', items: [], promise: null },
    reviews: { loaded: false, loading: false, error: '', items: [], promise: null },
    points: { loaded: false, loading: false, error: '', ledger: [], balance: 0, rule: null, promise: null },
    health: { loaded: false, loading: false, error: '', data: null, promise: null },
    chats: {},
    busy: {},
    sheet: { open: false, type: '', id: '', prevFocus: null },
    gate: { step: 'phone', phone: '', code: '', sending: false, verifying: false, error: '', notice: '', resendAt: 0, timer: null },
    audit: []
  };

  /* ---------- 문자열 · 숫자 ---------- */
  OPS.esc = function (s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  };
  var esc = OPS.esc;
  OPS.digits = function (v) { return String(v == null ? '' : v).replace(/[^0-9]/g, ''); };
  OPS.normPhone = function (v) {
    var d = OPS.digits(v);
    if (/^82/.test(d) && d.charAt(2) === '1') d = '0' + d.slice(2);
    if (d.charAt(0) !== '0' && d.length === 10) d = '0' + d;
    return d;
  };
  OPS.fmtPhoneInput = function (v) {
    var d = OPS.digits(v).slice(0, 11);
    if (d.length > 7) return d.slice(0, 3) + '-' + d.slice(3, 7) + '-' + d.slice(7);
    if (d.length > 3) return d.slice(0, 3) + '-' + d.slice(3);
    return d;
  };
  OPS.fmtPhone = function (v) {
    var d = OPS.digits(v).slice(0, 11);
    if (d.length === 11) return d.slice(0, 3) + '-' + d.slice(3, 7) + '-' + d.slice(7);
    if (d.length === 10) return d.slice(0, 3) + '-' + d.slice(3, 6) + '-' + d.slice(6);
    return d || '';
  };
  /* v257 — 경력 표기 단일 소스: 지원서·승인 행의 careerYears(1~70 숫자)를 먼저 쓰고, 없으면 career 문구를 그대로 쓴다. */
  OPS.careerTxt = function (row) {
    var n = Number(row && row.careerYears);
    if (isFinite(n) && n > 0 && n <= 70) return Math.round(n) + '년';
    return String((row && row.career) || '').trim();
  };
  OPS.won = function (n) {
    var v = Math.round(Number(n) || 0);
    try { return v.toLocaleString('ko-KR') + '원'; } catch (e) { return String(v).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원'; }
  };
  OPS.man = function (n) {
    var v = Math.round((Number(n) || 0) / 10000);
    try { return v.toLocaleString('ko-KR'); } catch (e) { return String(v); }
  };
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  OPS.fmtAt = function (iso) {
    var s = String(iso || '').trim();
    if (!s) return '';
    var m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(s);
    if (m) return m[1] + '.' + m[2] + '.' + m[3] + ' ' + m[4] + ':' + m[5];
    return s.replace('T', ' ').slice(0, 16);
  };
  OPS.fmtAtShort = function (iso) {
    var s = String(iso || '').trim();
    if (!s) return '';
    var m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(s);
    if (!m) return s.replace('T', ' ').slice(0, 16);
    var key = m[1] + '-' + m[2] + '-' + m[3];
    if (key === OPS.todayKey()) return m[4] + ':' + m[5];
    if (m[1] === String(new Date().getFullYear())) return Number(m[2]) + '.' + Number(m[3]) + ' ' + m[4] + ':' + m[5];
    return m[2] + '.' + m[3] + ' ' + m[4] + ':' + m[5];
  };
  OPS.fmtAtFull = function (iso) {
    var s = String(iso || '').trim();
    if (!s) return '—';
    var m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(s);
    if (m) return m[1] + '.' + m[2] + '.' + m[3] + ' ' + m[4] + ':' + m[5];
    return s.replace('T', ' ').slice(0, 16);
  };
  OPS.localKeyOf = function (iso) {
    var s = String(iso || '').trim();
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
    if (!m) return '';
    /* ISO 에 오프셋이 있으면 로컬(KST) 날짜로 보정한다 */
    if (/[+-]\d{2}:?\d{2}$|Z$/i.test(s)) {
      var d = new Date(s);
      if (!isNaN(d.getTime())) return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
    }
    return m[1] + '-' + m[2] + '-' + m[3];
  };
  OPS.todayKey = function () {
    var d = new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  };
  OPS.todayLabel = function () {
    var d = new Date();
    var wd = ['일', '월', '화', '수', '목', '금', '토'][d.getDay()];
    return (d.getMonth() + 1) + '월 ' + d.getDate() + '일 ' + wd + '요일';
  };
  OPS.safeUrl = function (u) {
    var s = String(u || '').trim();
    return /^https:\/\/[^\s"'<>]+$/i.test(s) ? s : '';
  };
  OPS.icon = function (name, opt) {
    opt = opt || {};
    var sz = opt.size || 22;
    var cls = 'ic' + (opt.cls ? ' ' + opt.cls : '');
    return '<svg class="' + cls + '" width="' + sz + '" height="' + sz + '" aria-hidden="true" focusable="false"><use href="#i-' + name + '"/></svg>';
  };
  var icon = OPS.icon;

  /* ---------- 토스트 ---------- */
  OPS.toast = function (msg) {
    try {
      var el = D.getElementById('opsToast');
      if (!el) return;
      el.textContent = String(msg == null ? '' : msg);
      el.classList.add('is-show');
      clearTimeout(OPS.toast._t);
      OPS.toast._t = setTimeout(function () { el.classList.remove('is-show'); }, 2600);
    } catch (e) {}
  };

  /* ---------- 이 기기 감사 로그(운영 조치 기록) ---------- */
  function readAudit() {
    try { var a = JSON.parse(W.localStorage.getItem(KEYS.audit) || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; }
  }
  OPS.auditLog = function (action, detail) {
    try {
      var list = readAudit();
      list.unshift({ at: new Date().toISOString(), action: String(action || ''), detail: String(detail || '') });
      W.localStorage.setItem(KEYS.audit, JSON.stringify(list.slice(0, 60)));
      OPS.state.audit = list.slice(0, 60);
    } catch (e) {}
  };
  OPS.readAudit = function () { OPS.state.audit = readAudit(); return OPS.state.audit; };

  /* ---------- 세션(환자 앱과 같은 키) ---------- */
  function nowSec() { return Math.floor(Date.now() / 1000); }
  function hashPhone(phone) {
    var h = 5381, d = OPS.digits(phone);
    for (var i = 0; i < d.length; i += 1) h = ((h * 33) ^ d.charCodeAt(i)) >>> 0;
    return h.toString(36);
  }
  OPS.adminSession = function () {
    try {
      var a = JSON.parse(W.localStorage.getItem(KEYS.admin) || 'null');
      if (a && a.token && (!Number(a.trust_until || 0) || Number(a.trust_until) > nowSec())) return a;
    } catch (e) {}
    return null;
  };
  OPS.authSession = function () {
    try {
      var s = JSON.parse(W.localStorage.getItem(KEYS.auth) || 'null');
      if (s && (s.token || s.access_token)) {
        var until = Number(s.trust_until || 0);
        if (!until || until > nowSec()) return s;
      }
    } catch (e) {}
    return null;
  };
  OPS.adminToken = function () {
    var a = OPS.adminSession();
    if (a) return String(a.token);
    var s = OPS.authSession();
    if (s && s.admin === true && s.admin_token) return String(s.admin_token);
    return '';
  };
  OPS.isAdmin = function () {
    if (OPS.isDemo()) return true;
    return !!OPS.adminToken();
  };
  OPS.saveLogin = function (d, phone) {
    var now = nowSec(), iso = new Date().toISOString(), until = now + TRUST_SEC;
    var p = OPS.normPhone(phone);
    var sess = {
      token: String(d.token || ''), provider: 'otp', phone: p,
      user: { id: 'usr_otp_' + hashPhone(p), phone: p },
      token_expires_at: now + Number(d.expires_in || 1800),
      trust_until: until, saved_at: iso,
      admin: d.admin === true, role: String(d.role || 'user')
    };
    if (d.admin === true && d.admin_token) {
      sess.admin_token = String(d.admin_token);
      try {
        W.localStorage.setItem(KEYS.admin, JSON.stringify({ token: String(d.admin_token), phone: p, saved_at: iso, trust_until: until }));
      } catch (e) {}
    }
    if (!sess.token) { var err = new Error('verify_failed'); err.code = 'verify_failed'; throw err; }
    try { W.localStorage.setItem(KEYS.auth, JSON.stringify(sess)); } catch (e2) {}
    return sess;
  };
  OPS.logout = function () {
    try { W.localStorage.removeItem(KEYS.auth); } catch (e) {}
    try { W.localStorage.removeItem(KEYS.admin); } catch (e) {}
    try { W.localStorage.removeItem(KEYS.signup); } catch (e) {}
    try { W.localStorage.removeItem(KEYS.kakao); } catch (e) {}
    OPS.state.sessionExpired = false;
    OPS.state.sheet.open = false;
  };

  /* ---------- 중계 서버 요청 ---------- */
  function request(method, path, params, body, opts) {
    opts = opts || {};
    if (OPS.isDemo()) {
      var de = new Error('DEMO_BLOCKED'); de.code = 'demo'; return Promise.reject(de);
    }
    var headers = {};
    if (!opts.noAuth) { var tok = OPS.adminToken(); if (tok) headers['X-Admin-Token'] = tok; }
    if (body != null) headers['Content-Type'] = 'application/json';
    var qs = '';
    if (params) {
      qs = Object.keys(params).filter(function (k) { return params[k] !== undefined && params[k] !== null && params[k] !== ''; })
        .map(function (k) { return encodeURIComponent(k) + '=' + encodeURIComponent(params[k]); }).join('&');
    }
    var ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var timer = setTimeout(function () { try { if (ctrl) ctrl.abort(); } catch (e) {} }, opts.timeout || 15000);
    var url = API + path + (qs ? '?' + qs : '');
    var init = { method: method, headers: headers, cache: 'no-store', credentials: 'omit', signal: ctrl ? ctrl.signal : undefined };
    if (body != null) init.body = JSON.stringify(body);
    var p;
    try { p = W.fetch(url, init); } catch (e0) { p = Promise.reject(e0); }
    return p.then(function (r) {
      return r.text().then(function (t) {
        clearTimeout(timer);
        var d = {};
        try { d = t ? JSON.parse(t) : {}; } catch (e) {}
        if (!d || typeof d !== 'object') d = {};
        return { status: r.status, body: d };
      });
    }).catch(function (err) {
      clearTimeout(timer);
      var e = new Error((err && err.name === 'AbortError') ? 'timeout' : 'network');
      e.code = (err && err.name === 'AbortError') ? 'timeout' : 'network';
      throw e;
    });
  }
  OPS.apiGet = function (path, params, opts) { return request('GET', path, params, null, opts); };
  OPS.apiPost = function (path, body, opts) { return request('POST', path, null, body || {}, opts); };
  OPS.apiDelete = function (path, body, opts) { return request('DELETE', path, null, body || {}, opts); };

  OPS.errText = function (code) {
    switch (String(code || '')) {
      case 'admin_required': return '관리자 인증이 필요해요(만료됐을 수 있어요). 다시 로그인한 뒤 시도해 주세요.';
      case 'auth_required': return '인증이 필요해요. 다시 로그인해 주세요.';
      case 'network': return '서버에 닿지 못했어요. 네트워크를 확인한 뒤 다시 시도해 주세요.';
      case 'timeout': return '서버 응답이 늦어지고 있어요. 잠시 뒤 다시 시도해 주세요.';
      case 'not_found': return '해당 내용을 찾지 못했어요. 새로고침해 주세요.';
      case 'invalid_status': return '이 상태로는 바꿀 수 없어요.';
      case 'cancel_reason_required': return '취소 사유를 입력해 주세요.';
      case 'invalid_cancel_reason': return '취소 사유가 너무 길어요. 200자 이하로 적어 주세요.';
      case 'order_id_required': return '주문번호가 없어요. 목록을 새로고침해 주세요.';
      case 'order_not_found': return '주문을 찾지 못했어요. 목록을 새로고침해 주세요.';
      case 'already_canceled': return '이미 취소된 주문이에요.';
      case 'not_cancelable': return '결제완료 상태의 주문만 취소할 수 있어요.';
      case 'cancel_in_progress': return '이미 취소를 처리 중이에요. 잠시 뒤 새로고침해 주세요.';
      case 'toss_timeout': return '토스 응답이 지연되고 있어요. 잠시 뒤 새로고침으로 결과를 확인해 주세요.';
      case 'toss_invalid_response': return '토스 응답을 확인하지 못했어요. 잠시 뒤 새로고침으로 결과를 확인해 주세요.';
      case 'ip_rate_limited': return '요청이 너무 많아요. 잠시 뒤 다시 시도해 주세요.';
      case 'pay_not_configured': return '결제 서버 설정이 되어 있지 않아요.';
      case 'pay_disabled': return '결제 기능이 꺼져 있어요.';
      case 'text_too_long': return '내용이 너무 길어요. 조금 줄여 주세요.';
      case 'invalid_phone': return '전화번호를 다시 확인해 주세요.';
      case 'name_required': return '이름을 2자 이상 적어 주세요.';
      case 'demo': return '시연 모드예요. 실제 서버에는 반영되지 않아요.';
      default: {
        var c = String(code || '');
        if (/^http_\d+$/.test(c)) c = '';
        return '처리하지 못했어요' + (c ? ' (' + c + ')' : '') + '. 잠시 뒤 다시 시도해 주세요.';
      }
    }
  };

  /* ---------- 시연용 예시 데이터(실서버 호출 0) ---------- */
  function demoIntake() {
    var t = OPS.todayKey();
    return [
      { id: 'BK261231-DEMO1', kind: 'booking', status: 'received', receivedAt: t + 'T09:12:00+09:00', name: '김○은', phone: '01000001234', phoneMasked: '010-****-1234', region: '경기 고양시 일산동구', symptoms: '무릎 수술 후 보행·계단 불편', wishTime: '평일 오전', passName: '첫 방문 평가', passId: 'eval', note: '무릎 전방십자인대 수술 6주 차예요.', field: '', source: 'app' },
      { id: 'BK261231-DEMO2', kind: 'booking', status: 'confirmed', receivedAt: t + 'T08:40:00+09:00', name: '박○호', phone: '01000005678', phoneMasked: '010-****-5678', region: '파주시 야당동', symptoms: '허리 디스크 · 오래 앉으면 통증', wishTime: '오늘 오후', passName: '4회권', passId: 'p4', note: '', field: '', source: 'app', dateIso: t, time: '14:00', teacher: '김하늘', memo: '' },
      { id: 'BK261230-DEMO3', kind: 'booking', status: 'contacted', receivedAt: '2026-12-30T17:22:00+09:00', name: '이○숙', phone: '01000009999', phoneMasked: '010-****-9999', region: '일산동구 백석동', symptoms: '[전화 문의] 8회권 결제 전에 선생님 경력을 알고 싶어요', wishTime: '전화 문의 · 오전', passName: '전화 문의', passId: 'consult', note: '8회권 결제 전에 선생님 경력을 알고 싶어요', field: '전화 문의', source: 'consult' },
      { id: 'TC261231-DEMO4', kind: 'teacher', status: 'received', receivedAt: t + 'T10:05:00+09:00', name: '최○우', phone: '01000002222', phoneMasked: '010-****-2222', region: '고양시 일산동구', field: '근골격계·수술 후', career: '7년', careerYears: 7, license: '물리치료사', licenseYear: 2019, docs: ['면허증', '경력증명서', '보험증권'], days: ['월', '수', '금'], times: ['오전', '오후'], districts: ['고양시 일산동구', '파주시'], intro: '정형 수술 후 보행 재활을 주로 합니다.' },
      { id: 'TC261230-DEMO5', kind: 'teacher', status: 'approved', receivedAt: '2026-12-30T11:30:00+09:00', name: '김○늘', phone: '01000002041', phoneMasked: '010-****-2041', region: '파주시 운정동', field: '뇌졸중·신경계', career: '10년', careerYears: 10, license: '작업치료사', licenseYear: 2014, docs: ['면허증', '경력증명서', '보험증권'], days: ['화', '목'], times: ['오전'], districts: ['파주시'], intro: '뇌졸중 후 일상동작 회복을 돕습니다.' }
    ];
  }
  function demoOrders() {
    var t = OPS.todayKey();
    return [
      { orderId: 'TT-261231-DEMO', status: 'done', tossStatus: 'DONE', passId: 'p4', passName: '4회권', kind: 'pass', amount: 360000, balanceAmount: 360000, method: '카드', easyPay: '', approvedAt: t + 'T10:15:00+09:00', createdAt: t + 'T10:14:40+09:00', receiptUrl: '', customerName: '김○은', phoneMasked: '010-****-1234', bookingId: '', localNo: '', cancels: [], lastError: '' },
      { orderId: 'TT-261230-DEMO', status: 'canceled', tossStatus: 'CANCELED', passId: 'p1', passName: '1회권', kind: 'pass', amount: 90000, balanceAmount: 0, method: '간편결제', easyPay: '토스페이', approvedAt: '2026-12-30T16:40:00+09:00', createdAt: '2026-12-30T16:39:30+09:00', receiptUrl: '', customerName: '박○호', phoneMasked: '010-****-5678', bookingId: '', localNo: '', lastError: '', cancels: [{ cancelAmount: 90000, cancelReason: '고객 환불 요청', canceledAt: '2026-12-30T17:05:00+09:00', cancelStatus: 'DONE', by: 'admin' }] }
    ];
  }
  function demoStaff() {
    return {
      ok: true, owner: { id: 'owner', name: '임현수', phoneMasked: '010-****-8577', roleLabel: '대표', addedAt: '', active: true, owner: true },
      staff: [
        { id: 'ST261229-DEMO1', name: '김하늘', phoneMasked: '010-****-2041', roleLabel: 'CS·배정', active: true, addedAt: '2026-12-29T10:20:00+09:00', owner: false, revokedAt: '' }
      ],
      summary: { ownerCount: 1, staffCount: 1 }, viewer: { owner: true }
    };
  }
  function demoTeachers() {
    return [
      { id: 'TC261230-DEMO5', name: '김○늘', license: '작업치료사', field: '뇌졸중·신경계', career: '10년', careerYears: 10, districts: ['파주시'], days: ['화', '목'], times: ['오전'], intro: '뇌졸중 후 일상동작 회복을 돕습니다.', licenseVerified: true, careerVerified: true, insuranceChecked: true, bookable: false }
    ];
  }
  function demoReviews() {
    return [
      { id: 'RV261230-DEMO1', maskedName: '김○', teacherName: '김하늘', stars: 5, text: '꼼꼼하게 평가해 주시고 집에서 할 운동을 알려 주셨어요.', tags: ['친절해요', '설명이 쉬워요'], status: 'pending', at: '2026-12-30T18:10:00+09:00' }
    ];
  }
  function demoPoints() {
    return { ledger: [{ id: 'PT261230-DEMO1', type: 'earn', amount: 10000, reason: '8회권 결제 적립', at: '2026-12-30T10:00:00+09:00' }], balance: 10000, rule: { reward: 10000, visits: 10 } };
  }
  OPS.demoIntake = demoIntake;
  OPS.demoOrders = demoOrders;

  /* ---------- 불러오기(공통) ---------- */
  function failCode(x) {
    if (x.status === 401 || (x.body && x.body.error === 'admin_required')) return 'admin_required';
    if (x.status !== 200 || !x.body || x.body.ok !== true) return (x.body && x.body.error) || ('http_' + x.status);
    return '';
  }
  OPS.onAdminRequired = function () {
    OPS.state.sessionExpired = true;
    OPS.render();
  };

  OPS.loadIntake = function (force) {
    var s = OPS.state.intake;
    if (s.loading && s.promise) return s.promise;
    if (s.loaded && !force) return Promise.resolve(s);
    if (OPS.isDemo()) {
      if (!s.loaded) { s.items = demoIntake(); s.loaded = true; s.error = ''; s.at = Date.now(); OPS.afterIntakeLoaded(); OPS.render(); }
      return Promise.resolve(s);
    }
    s.loading = true; s.error = '';
    if (!s.items.length) OPS.render();
    s.promise = OPS.apiGet('/api/intake/list', { limit: 100 }).then(function (x) {
      s.loading = false; s.promise = null;
      var fc = failCode(x);
      if (fc === 'admin_required') { s.error = 'admin_required'; OPS.onAdminRequired(); return s; }
      if (fc) { s.error = fc; OPS.render(); return s; }
      s.items = Array.isArray(x.body.items) ? x.body.items.filter(function (it) { return it && typeof it === 'object'; }) : [];
      s.loaded = true; s.error = ''; s.at = Date.now();
      OPS.afterIntakeLoaded();
      OPS.render();
      return s;
    }).catch(function (err) {
      s.loading = false; s.promise = null; s.error = (err && err.code) || 'network';
      OPS.render(); return s;
    });
    return s.promise;
  };

  OPS.loadOrders = function (force) {
    var s = OPS.state.orders;
    if (s.loading && s.promise) return s.promise;
    if (s.loaded && !force) return Promise.resolve(s);
    if (OPS.isDemo()) {
      if (!s.loaded) { s.items = demoOrders(); s.total = s.items.length; s.loaded = true; s.error = ''; s.at = Date.now(); OPS.render(); }
      return Promise.resolve(s);
    }
    s.loading = true; s.error = '';
    if (!s.items.length) OPS.render();
    s.promise = OPS.apiGet('/api/pay/orders', { limit: 100 }).then(function (x) {
      s.loading = false; s.promise = null;
      var fc = failCode(x);
      if (fc === 'admin_required') { s.error = 'admin_required'; OPS.onAdminRequired(); return s; }
      if (fc) { s.error = fc; OPS.render(); return s; }
      s.items = Array.isArray(x.body.items) ? x.body.items.filter(function (o) { return o && typeof o === 'object'; }) : [];
      try { s.total = Number(x.body.total != null ? x.body.total : s.items.length); } catch (e) { s.total = s.items.length; }
      s.loaded = true; s.error = ''; s.at = Date.now();
      OPS.render();
      return s;
    }).catch(function (err) {
      s.loading = false; s.promise = null; s.error = (err && err.code) || 'network';
      OPS.render(); return s;
    });
    return s.promise;
  };

  OPS.loadStaff = function (force) {
    var s = OPS.state.staff;
    if (s.loading && s.promise) return s.promise;
    if (s.loaded && !force) return Promise.resolve(s);
    if (OPS.isDemo()) {
      var dd = demoStaff();
      s.owner = dd.owner; s.items = dd.staff; s.summary = dd.summary; s.loaded = true; s.error = ''; s.promise = null;
      if (OPS.state.sub === 'staff' || (OPS.state.tab === 'more' && !OPS.state.sub)) OPS.render();
      return Promise.resolve(s);
    }
    s.loading = true; s.error = '';
    s.promise = OPS.apiGet('/api/admin/staff').then(function (x) {
      s.loading = false; s.promise = null;
      var fc = failCode(x);
      if (fc === 'admin_required') { s.error = 'admin_required'; OPS.onAdminRequired(); return s; }
      if (fc) { s.error = fc; if (OPS.state.sub === 'staff') OPS.render(); return s; }
      s.owner = x.body.owner || null;
      s.items = Array.isArray(x.body.staff) ? x.body.staff : [];
      s.summary = x.body.summary || null;
      s.loaded = true; s.error = '';
      if (OPS.state.sub === 'staff' || (OPS.state.tab === 'more' && !OPS.state.sub)) OPS.render();
      return s;
    }).catch(function (err) {
      s.loading = false; s.promise = null; s.error = (err && err.code) || 'network';
      if (OPS.state.sub === 'staff') OPS.render();
      return s;
    });
    return s.promise;
  };

  OPS.loadTeachers = function (force) {
    var s = OPS.state.teachers;
    if (s.loading && s.promise) return s.promise;
    if (s.loaded && !force) return Promise.resolve(s);
    if (OPS.isDemo()) {
      if (!s.loaded) { s.items = demoTeachers(); s.loaded = true; s.error = ''; OPS.renderIfSub('teacher'); }
      return Promise.resolve(s);
    }
    s.loading = true; s.error = '';
    s.promise = OPS.apiGet('/api/teachers/approved', null, { noAuth: true }).then(function (x) {
      s.loading = false; s.promise = null;
      if (x.status !== 200 || !x.body || x.body.ok !== true) { s.error = (x.body && x.body.error) || ('http_' + x.status); OPS.renderIfSub('teacher'); return s; }
      s.items = Array.isArray(x.body.items) ? x.body.items.filter(function (it) { return it && typeof it === 'object'; }) : [];
      s.loaded = true; s.error = '';
      OPS.renderIfSub('teacher');
      if (OPS.state.tab === 'more' && !OPS.state.sub) OPS.render();
      return s;
    }).catch(function (err) {
      s.loading = false; s.promise = null; s.error = (err && err.code) || 'network';
      OPS.renderIfSub('teacher');
      return s;
    });
    return s.promise;
  };

  OPS.loadReviews = function (force) {
    var s = OPS.state.reviews;
    if (s.loading && s.promise) return s.promise;
    if (s.loaded && !force) return Promise.resolve(s);
    if (OPS.isDemo()) {
      if (!s.loaded) { s.items = demoReviews(); s.loaded = true; s.error = ''; OPS.renderIfSub('reviews'); if (OPS.state.tab === 'more') OPS.render(); }
      return Promise.resolve(s);
    }
    s.loading = true; s.error = '';
    s.promise = OPS.apiGet('/api/reviews').then(function (x) {
      s.loading = false; s.promise = null;
      var fc = failCode(x);
      if (fc === 'admin_required') { s.error = 'admin_required'; }
      else if (fc) { s.error = fc; }
      else {
        s.items = Array.isArray(x.body.items) ? x.body.items : [];
        s.loaded = true; s.error = '';
      }
      OPS.renderIfSub('reviews');
      if (OPS.state.tab === 'more' && !OPS.state.sub) OPS.render();
      return s;
    }).catch(function (err) {
      s.loading = false; s.promise = null; s.error = (err && err.code) || 'network';
      OPS.renderIfSub('reviews');
      return s;
    });
    return s.promise;
  };

  OPS.loadPoints = function (force) {
    var s = OPS.state.points;
    if (s.loading && s.promise) return s.promise;
    if (s.loaded && !force) return Promise.resolve(s);
    if (OPS.isDemo()) {
      if (!s.loaded) { var dd = demoPoints(); s.ledger = dd.ledger; s.balance = dd.balance; s.rule = dd.rule; s.loaded = true; s.error = ''; OPS.renderIfSub('ledger'); }
      return Promise.resolve(s);
    }
    s.loading = true; s.error = '';
    s.promise = OPS.apiGet('/api/points').then(function (x) {
      s.loading = false; s.promise = null;
      var fc = failCode(x);
      if (fc === 'admin_required' || (x.status === 401)) { s.error = fc || 'auth_required'; }
      else if (fc) { s.error = fc; }
      else {
        s.ledger = Array.isArray(x.body.ledger) ? x.body.ledger : [];
        s.balance = Number(x.body.balance) || 0;
        s.rule = x.body.rule || null;
        s.loaded = true; s.error = '';
      }
      OPS.renderIfSub('ledger');
      return s;
    }).catch(function (err) {
      s.loading = false; s.promise = null; s.error = (err && err.code) || 'network';
      OPS.renderIfSub('ledger');
      return s;
    });
    return s.promise;
  };

  OPS.loadHealth = function (force) {
    var s = OPS.state.health;
    if (s.loading && s.promise) return s.promise;
    if (s.loaded && !force) return Promise.resolve(s);
    if (OPS.isDemo()) { s.loaded = true; s.error = ''; s.data = { ok: true, version: 'demo', today_sent: 0, daily_cap: 0, pay: { enabled: false } }; OPS.renderIfSub('tools'); return Promise.resolve(s); }
    s.loading = true; s.error = '';
    OPS.renderIfSub('tools');
    s.promise = OPS.apiGet('/health', null, { noAuth: true, timeout: 8000 }).then(function (x) {
      s.loading = false; s.promise = null;
      if (x.status !== 200 || !x.body || x.body.ok !== true) { s.error = (x.body && x.body.error) || ('http_' + x.status); }
      else { s.data = x.body; s.loaded = true; s.error = ''; }
      OPS.renderIfSub('tools');
      return s;
    }).catch(function (err) {
      s.loading = false; s.promise = null; s.error = (err && err.code) || 'network';
      OPS.renderIfSub('tools');
      return s;
    });
    return s.promise;
  };

  /* 1:1 채팅 스레드(확정·방문 완료 예약) — 목록에는 최근 6개 예약만 미리 읽는다 */
  OPS.loadChat = function (bookingId, force) {
    if (!bookingId) return Promise.resolve(null);
    var cur = OPS.state.chats[bookingId];
    if (cur && cur.loading) return cur.promise;
    if (cur && cur.loaded && !force) return Promise.resolve(cur);
    cur = OPS.state.chats[bookingId] = cur || { loaded: false, loading: true, error: '', msgs: [], promise: null };
    cur.loading = true; cur.error = '';
    if (OPS.isDemo()) {
      cur.loaded = true; cur.loading = false; cur.msgs = [{ id: 'demo', from: 'patient', text: '내일 방문 시간에 운동복을 준비하면 될까요?', at: new Date().toISOString().slice(0, 19) + '+09:00' }];
      return Promise.resolve(cur);
    }
    cur.promise = OPS.apiGet('/api/chat/messages', { bookingId: bookingId }).then(function (x) {
      cur.loading = false; cur.promise = null;
      if (x.status !== 200 || !x.body || x.body.ok !== true) { cur.error = (x.body && x.body.error) || ('http_' + x.status); return cur; }
      cur.msgs = Array.isArray(x.body.messages) ? x.body.messages : [];
      cur.loaded = true; cur.error = '';
      if (OPS.state.tab === 'consult' && !OPS.state.sub) OPS.render();
      return cur;
    }).catch(function (err) {
      cur.loading = false; cur.promise = null; cur.error = (err && err.code) || 'network';
      return cur;
    });
    return cur.promise;
  };

  OPS.afterIntakeLoaded = function () {
    /* 확정·방문 완료 예약의 1:1 채팅을 최근 6건만 미리 읽어 상담 탭 미리보기에 쓴다 */
    var items = OPS.state.intake.items || [];
    var ids = items.filter(function (it) { return it && it.kind === 'booking' && (it.status === 'confirmed' || it.status === 'completed') && it.id; })
      .slice(0, 6).map(function (it) { return it.id; });
    ids.forEach(function (id) {
      if (!OPS.state.chats[id]) {
        OPS.state.chats[id] = { loaded: false, loading: false, error: '', msgs: [], promise: null };
        OPS.loadChat(id).then(function () { if (OPS.state.tab === 'consult' && !OPS.state.sub) OPS.render(); });
      }
    });
    /* 승인된 선생님 목록은 선생님 관리·지역 화면용 — 관리자면 미리 읽어 둔다 */
    if (OPS.isAdmin()) { if (!OPS.state.teachers.loaded) OPS.loadTeachers(); }
  };

  /* ---------- 도메인 분류 ---------- */
  var STATUS = {
    received: { label: '접수', cls: 'is-wait' },
    contacted: { label: '연락 완료', cls: 'is-wait' },
    assigned: { label: '배정 완료', cls: 'is-blue' },
    confirmed: { label: '확정', cls: 'is-blue' },
    rescheduled: { label: '일정 변경', cls: 'is-wait' },
    requested: { label: '일정 변경 요청', cls: 'is-wait' },
    completed: { label: '방문 완료', cls: 'is-done' },
    done: { label: '처리 완료', cls: 'is-done' },
    canceled: { label: '취소', cls: 'is-off' },
    no_show: { label: '노쇼', cls: 'is-off' },
    approved: { label: '승인', cls: 'is-done' },
    rejected: { label: '반려', cls: 'is-off' },
    pending: { label: '결제 대기', cls: 'is-wait' },
    confirming: { label: '확인 중', cls: 'is-wait' },
    partial_canceled: { label: '부분 취소', cls: 'is-off' }
  };
  OPS.statusMeta = function (st) { return STATUS[String(st || '')] || { label: String(st || '대기'), cls: '' }; };
  OPS.isConsult = function (it) {
    if (!it || it.kind === 'teacher') return false;
    var pid = String(it.passId || '').toLowerCase();
    if (pid === 'consult') return true;
    var pn = String(it.passName || '');
    return /전화\s*문의|오픈\s*알림|합류\s*알림|예약\s*오픈\s*(?:알림|안내)|환불|문의/.test(pn) && !/권|평가/.test(pn);
  };
  OPS.isRefund = function (it) {
    if (!it) return false;
    return /환불/.test(String(it.passName || '')) || /환불/.test(String(it.field || '')) || /환불/.test(String(it.symptoms || '')) || /환불/.test(String(it.note || ''));
  };
  OPS.kindChip = function (it) {
    if (!it) return { cls: 'is-gray', label: '기타' };
    if (it.kind === 'teacher') return { cls: 'is-teacher', label: '지원' };
    if (OPS.isRefund(it)) return { cls: 'is-refund', label: '환불' };
    if (OPS.isConsult(it)) return { cls: 'is-consult', label: '문의' };
    if (String(it.passId) === 'eval') return { cls: '', label: '무료 평가' };
    return { cls: '', label: '예약' };
  };
  OPS.consultTag = function (it) {
    if (OPS.isRefund(it)) return '환불';
    var pn = String(it.passName || '');
    if (/오픈\s*알림|예약\s*오픈\s*안내|합류\s*알림/.test(pn)) return '알림 신청';
    if (/전화\s*문의/.test(pn)) return '전화 문의';
    return '상담 문의';
  };
  OPS.isWaitStatus = function (st) {
    return st === 'received' || st === 'contacted' || st === 'rescheduled' || st === 'requested';
  };
  OPS.isDoneStatus = function (st) {
    return st === 'assigned' || st === 'confirmed' || st === 'completed' || st === 'approved';
  };
  OPS.TEACHER_TARGETS = [
    { key: 'contacted', label: '연락 완료' },
    { key: 'approved', label: '승인' },
    { key: 'rejected', label: '반려', danger: true }
  ];
  OPS.BOOKING_TARGETS = [
    { key: 'contacted', label: '연락 완료' },
    { key: 'assigned', label: '배정 완료' },
    { key: 'confirmed', label: '확정' },
    { key: 'completed', label: '방문 완료' },
    { key: 'rescheduled', label: '일정 변경' },
    { key: 'no_show', label: '노쇼', danger: true },
    { key: 'canceled', label: '취소', danger: true }
  ];

  /* ---------- 조건부 렌더 ---------- */
  OPS.renderIfSub = function (name) {
    if (OPS.state.sub === name && OPS.isAdmin()) OPS.render();
  };

  /* ---------- 1:1 채팅 도우미 ---------- */
  OPS.chatSummary = function (bookingId) {
    var ch = OPS.state.chats[bookingId];
    if (!ch || !ch.msgs || !ch.msgs.length) return null;
    var msgs = ch.msgs;
    var last = msgs[msgs.length - 1];
    var unread = 0;
    for (var i = msgs.length - 1; i >= 0; i -= 1) {
      if (msgs[i].from === 'patient') unread += 1; else break;
    }
    return { last: last, unread: unread, count: msgs.length };
  };

  /* ---------- 이벤트 위임 ---------- */
  OPS.on = function (sel, fn) { OPS._handlers = OPS._handlers || []; OPS._handlers.push([sel, fn]); };
  OPS.dispatchClick = function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    var hs = OPS._handlers || [];
    for (var i = 0; i < hs.length; i += 1) {
      var el = t.closest(hs[i][0]);
      if (el) { if (hs[i][1](e, el) === true) return; }
    }
  };

  /* ---------- 서버 액션: 접수 상태 변경 ---------- */
  OPS.changeIntakeStatus = function (kind, id, status) {
    var key = 'intake:' + id + ':' + status;
    if (OPS.state.busy[key]) return;
    if (OPS.isDemo()) { OPS.toast('시연 모드예요. 실제 서버에는 반영되지 않아요.'); return; }
    var it = OPS.findIntake(id);
    if (!it) { OPS.toast(OPS.errText('not_found')); return; }
    OPS.state.busy[key] = true;
    OPS.setSheetError('');
    OPS.renderSheet();
    OPS.apiPost('/api/intake/status', { kind: kind || (it.kind === 'teacher' ? 'teacher' : 'booking'), id: id, status: status }).then(function (x) {
      delete OPS.state.busy[key];
      if (x.status === 200 && x.body && x.body.ok === true) {
        it.status = status;
        it.updatedAt = x.body.updatedAt || new Date().toISOString();
        var hist = Array.isArray(it.history) ? it.history.slice() : [];
        hist.push({ at: it.updatedAt, status: status, by: 'admin' });
        it.history = hist.slice(-30);
        if (x.body.item && typeof x.body.item === 'object') {
          var nx = x.body.item;
          Object.keys(nx).forEach(function (k) { if (k !== 'phone') it[k] = nx[k]; });
        }
        OPS.auditLog('접수 상태 변경', (it.name || '') + ' · ' + OPS.statusMeta(status).label + ' · ' + id);
        OPS.toast('상태를 바꿨어요 · ' + OPS.statusMeta(status).label);
        OPS.render();
        OPS.renderSheet();
        if (OPS.state.tab === 'today' || OPS.state.tab === 'assign') { /* 이미 로컬 반영됨 */ }
        OPS.loadIntake(true);
      } else {
        var code = (x.body && x.body.error) || ('http_' + x.status);
        if (code === 'admin_required') { OPS.state.sessionExpired = true; OPS.render(); }
        OPS.setSheetError(OPS.errText(code));
        OPS.renderSheet();
      }
    }).catch(function (err) {
      delete OPS.state.busy[key];
      OPS.setSheetError(OPS.errText((err && err.code) || 'network'));
      OPS.renderSheet();
    });
  };

  OPS.findIntake = function (id) {
    var items = OPS.state.intake.items || [];
    for (var i = 0; i < items.length; i += 1) if (items[i] && items[i].id === id) return items[i];
    return null;
  };
  OPS.findOrder = function (orderId) {
    var items = OPS.state.orders.items || [];
    for (var i = 0; i < items.length; i += 1) if (items[i] && items[i].orderId === orderId) return items[i];
    return null;
  };
  OPS.setSheetError = function (msg) {
    var el = D.getElementById('opsSheetErr');
    if (el) { el.textContent = String(msg || ''); el.hidden = !msg; }
  };
})();

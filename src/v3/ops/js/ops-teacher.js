/* ==========================================================================
   똑똑쌤 v253→v257 — 선생님 페이지 v3 (#screen=tp-home) + 알림함 · 보호자 리포트 미리보기
   · 390px 모바일 전용 풀프레임 · 운영 콘솔과 같은 v3 토큰·컴포넌트 재사용
   · 하단 캡슐 5탭: 오늘 · 일정 · 환자 · 정산 · 내 정보
   · 인증: 환자 앱과 같은 세션(ttokttok_auth_session_v1 · ttokttok_signup_v1) —
           미인증이면 선생님 OTP 게이트, 통과 후 GET /api/bookings 로 선생님 계정 확인
   · 실데이터만 표시한다 — 응답이 없거나 실패하면 0 · 미연결 · 준비 중으로 정직하게 적는다(가짜 숫자 금지).
     수락·거절·마감·예외일·정기 스케줄은 서버 일정 원장 API가 없어 이 기기에만 저장한다(정직 안내).
   ========================================================================== */
(function () {
  'use strict';
  var W = window, D = document, OPS = W.OPS;
  if (!OPS) return;
  var esc = OPS.esc, icon = OPS.icon;

  var TP_TABS = ['today', 'schedule', 'patients', 'settle', 'my'];
  var TP_TAB_META = {
    today: { label: '오늘', ic: 'sun' },
    schedule: { label: '일정', ic: 'calendar' },
    patients: { label: '환자', ic: 'people' },
    settle: { label: '정산', ic: 'card' },
    my: { label: '내 정보', ic: 'user' }
  };
  var LOCAL_KEY = 'ttokttok_tp_local_v253';
  var WEEK = ['일', '월', '화', '수', '목', '금', '토'];
  var TP_STATUS = {
    received: { label: '요청', cls: 'is-wait' },
    contacted: { label: '연락 완료', cls: 'is-wait' },
    assigned: { label: '배정', cls: 'is-blue' },
    confirmed: { label: '확정', cls: 'is-blue' },
    /* v255 — 환자 앱 상태기계(v160)의 'requested'(일정 변경 요청) 도 대기로 본다 — 벨 배지·대기 요청에서 누락 0 */
    requested: { label: '일정 변경 요청', cls: 'is-wait' },
    rescheduled: { label: '일정 변경', cls: 'is-wait' },
    completed: { label: '방문 완료', cls: 'is-done' },
    done: { label: '완료', cls: 'is-done' },
    canceled: { label: '취소', cls: 'is-off' },
    no_show: { label: '노쇼', cls: 'is-off' },
    declined: { label: '거절', cls: 'is-off' }
  };
  OPS.TP_TABS = TP_TABS;

  OPS.tp = {
    tab: 'today',
    gate: { step: 'phone', phone: '', code: '', sending: false, verifying: false, error: '', notice: '', resendAt: 0, timer: null },
    roleOk: false,
    roleChecked: false,
    roleError: '',
    bookings: { loaded: false, loading: false, error: '', items: [], promise: null },
    profile: { loaded: false, loading: false, error: '', app: null, approved: null, promise: null },
    records: {},
    chats: {},
    month: '',
    selDay: '',
    local: null,
    busy: {}
  };

  /* ---------- 날짜 도우미 ---------- */
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function daysInMonth(y, m) { return new Date(y, m, 0).getDate(); }
  function keyOf(y, m, d) { return y + '-' + pad2(m) + '-' + pad2(d); }
  function addDays(key, n) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(key || ''));
    if (!m) return '';
    var d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]) + (n || 0));
    return keyOf(d.getFullYear(), d.getMonth() + 1, d.getDate());
  }
  OPS.tpAddDays = addDays;
  function monthOf(key) { return String(key || '').slice(0, 7); }
  function monthLabel(mk) {
    var m = /^(\d{4})-(\d{2})$/.exec(String(mk || ''));
    return m ? (Number(m[1]) + '년 ' + Number(m[2]) + '월') : '';
  }
  function dayLabel(key) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(key || ''));
    if (!m) return '';
    var d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    return Number(m[2]) + '월 ' + Number(m[3]) + '일 ' + WEEK[d.getDay()] + '요일';
  }
  OPS.tpDayLabel = dayLabel;
  function shortDay(key) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(key || ''));
    if (!m) return '';
    return Number(m[2]) + '.' + Number(m[3]);
  }
  OPS.tpShortDay = shortDay;
  function weekdayOf(key) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(key || ''));
    if (!m) return '';
    return WEEK[new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])).getDay()];
  }

  /* ---------- 기기 저장(일정 결정 · 마감 · 정기 스케줄) ---------- */
  function defaultLocal() { return { regular: null, decisions: {}, dayStatus: {}, visits: {}, fixed: {}, notifSeen: {} }; }
  OPS.tpLocal = function () {
    var t = OPS.tp;
    if (t.local) return t.local;
    var v = null;
    try { v = JSON.parse(W.localStorage.getItem(LOCAL_KEY) || 'null'); } catch (e) { v = null; }
    if (!v || typeof v !== 'object') v = defaultLocal();
    if (!v.regular) v.regular = null;
    if (!v.decisions || typeof v.decisions !== 'object') v.decisions = {};
    if (!v.dayStatus || typeof v.dayStatus !== 'object') v.dayStatus = {};
    if (!v.visits || typeof v.visits !== 'object') v.visits = {};
    if (!v.fixed || typeof v.fixed !== 'object') v.fixed = {};
    if (!v.notifSeen || typeof v.notifSeen !== 'object') v.notifSeen = {};
    t.local = v;
    return v;
  };
  function saveLocal() {
    try { W.localStorage.setItem(LOCAL_KEY, JSON.stringify(OPS.tpLocal())); } catch (e) {}
  }

  /* ---------- 상태·파생 ---------- */
  OPS.tpStatusKey = function (bk) {
    if (!bk) return '';
    var loc = OPS.tpLocal();
    var dec = loc.decisions[bk.id];
    var st = String(bk.status || '');
    if (dec === 'accepted' && (st === 'received' || st === 'contacted' || st === 'rescheduled' || st === 'requested')) return 'confirmed';
    if (dec === 'rejected' && (st === 'received' || st === 'contacted' || st === 'rescheduled' || st === 'requested')) return 'declined';
    return st;
  };
  OPS.tpStatusMeta = function (k) { return TP_STATUS[String(k || '')] || { label: String(k || '대기'), cls: '' }; };
  function isPendingKey(k) { return k === 'received' || k === 'contacted' || k === 'rescheduled' || k === 'requested'; }
  function isVisitKey(k) { return k === 'assigned' || k === 'confirmed' || k === 'completed' || k === 'done'; }

  OPS.tpDerived = function () {
    var t = OPS.tp;
    var items = t.bookings.items || [];
    var today = OPS.todayKey();
    var thisMonth = monthOf(today);
    var todayVisits = [], pending = [], undated = [], completedThisMonth = [], completed = [];
    items.forEach(function (bk) {
      if (!bk || !bk.id) return;
      var k = OPS.tpStatusKey(bk);
      var date = String(bk.dateIso || '');
      if (isPendingKey(k)) {
        if (date === today) pending.push(bk);
        else if (!date) undated.push(bk);
        else pending.push(bk);
      }
      if (date === today && isVisitKey(k) && k !== 'completed' && k !== 'done') todayVisits.push(bk);
      else if (date === today && (k === 'completed' || k === 'done')) todayVisits.push(bk);
      if (k === 'completed' || k === 'done') {
        completed.push(bk);
        if (monthOf(date) === thisMonth) completedThisMonth.push(bk);
      }
    });
    function byTime(a, b) { return String(a.dateIso || '') === String(b.dateIso || '') ? String(a.time || '').localeCompare(String(b.time || '')) : String(a.dateIso || '').localeCompare(String(b.dateIso || '')); }
    todayVisits.sort(byTime);
    pending.sort(byTime);
    var needsJournal = 0;
    todayVisits.forEach(function (bk) {
      var k = OPS.tpStatusKey(bk);
      if (k === 'completed' || k === 'done') return;
      var rec = t.records[bk.id];
      var hasJournal = !!(rec && rec.loaded && (rec.items || []).some(function (r) { return r && r.kind === 'journal'; }));
      if (!hasJournal) needsJournal += 1;
    });
    var monthAmount = completedThisMonth.length * 70000;
    return {
      today: today, thisMonth: thisMonth, items: items, todayVisits: todayVisits, pending: pending, undated: undated,
      completed: completed, completedThisMonth: completedThisMonth, needsJournal: needsJournal, monthAmount: monthAmount
    };
  };

  /* ---------- 환자 묶음 ---------- */
  OPS.tpPatientKey = function (bk) {
    if (!bk) return '';
    return encodeURIComponent(String(bk.name || '') + '|' + String(bk.phoneMasked || ''));
  };
  OPS.tpPatients = function () {
    var items = (OPS.tp.bookings.items || []).slice();
    var map = {}, order = [];
    items.forEach(function (bk) {
      if (!bk || !bk.id) return;
      var key = OPS.tpPatientKey(bk);
      if (!map[key]) { map[key] = { key: key, name: bk.name || '이름 없음', phoneMasked: bk.phoneMasked || '', region: bk.region || '', passName: bk.passName || '', bookings: [] }; order.push(key); }
      map[key].bookings.push(bk);
      if (bk.region) map[key].region = bk.region;
      if (bk.passName) map[key].passName = bk.passName;
    });
    var today = OPS.todayKey();
    var list = order.map(function (k) {
      var p = map[k];
      p.bookings.sort(function (a, b) { return String(b.dateIso || '').localeCompare(String(a.dateIso || '')) || String(b.time || '').localeCompare(String(a.time || '')); });
      var next = null, done = 0;
      p.bookings.forEach(function (bk) {
        var st = OPS.tpStatusKey(bk);
        if (st === 'completed' || st === 'done') done += 1;
        if ((st === 'confirmed' || st === 'assigned') && bk.dateIso && String(bk.dateIso) >= today) {
          if (!next || String(bk.dateIso) + String(bk.time || '') < String(next.dateIso) + String(next.time || '')) next = bk;
        }
      });
      p.next = next; p.done = done; p.total = p.bookings.length;
      p.lastAt = String(p.bookings[0].dateIso || p.bookings[0].receivedAt || '');
      return p;
    });
    list.sort(function (a, b) { return String(b.lastAt).localeCompare(String(a.lastAt)); });
    return list;
  };
  OPS.tpPatientByKey = function (key) {
    var list = OPS.tpPatients();
    for (var i = 0; i < list.length; i += 1) if (list[i].key === key) return list[i];
    return null;
  };
  OPS.tpFindBooking = function (id) {
    var items = OPS.tp.bookings.items || [];
    for (var i = 0; i < items.length; i += 1) if (items[i] && items[i].id === id) return items[i];
    return null;
  };

  /* ---------- v254 · 알림함(실데이터 파생 알림만) ----------
     서버 푸시·문자·카카오 발송은 아직 연동 전이라, 앱이 실제로 읽은 예약·기록에서 생긴 알림만 모아 보여준다.
     · 새 방문 요청(아직 수락·거절 전) · 오늘 방문(일지 작성 여부) · 최근 방문 완료(지난 14일) · 저장된 평가 기록
     · 가짜 알림 0 — 예약·기록 배열이 비면 알림도 0이다(빈 상태 안내).
     · 읽음 표시(notifSeen)는 이 기기에만 저장한다. */
  OPS.tpNotifications = function () {
    var t = OPS.tp;
    if (!t.bookings.loaded) return [];
    var items = t.bookings.items || [];
    var today = OPS.todayKey();
    var fromDay = addDays(today, -14);
    var out = [];
    function atOf(bk) {
      var d = String(bk.dateIso || '');
      var tm = String(bk.time || '').slice(0, 5);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return String(bk.receivedAt || '');
      return d + 'T' + (/^\d{2}:\d{2}$/.test(tm) ? tm : '00:00') + ':00';
    }
    function subOf(bk) { return [bk.passName, bk.region].filter(Boolean).join(' · '); }
    items.forEach(function (bk) {
      if (!bk || !bk.id) return;
      var k = OPS.tpStatusKey(bk);
      var nm = bk.name || '이름 없음';
      var pkey = OPS.tpPatientKey(bk);
      var date = String(bk.dateIso || '');
      var whenTxt = date ? (shortDay(date) + ' ' + (bk.time || '')).trim() : (bk.wishTime || '일정 미정');
      if (isPendingKey(k)) {
        /* v255 — 일정 변경 요청(rescheduled·requested)은 '일정 변경 요청' 알림으로 구분해 누락 없이 배지에 넣는다 */
        var isChange = (k === 'rescheduled' || k === 'requested');
        var stamp = isChange ? String(bk.updatedAt || bk.receivedAt || '') : String(bk.receivedAt || '');
        var stampTxt = OPS.fmtAtShort(stamp);
        out.push({ id: (isChange ? 'chg:' : 'req:') + bk.id, kind: isChange ? 'change' : 'request', ic: 'mail', tone: 'warn',
          title: (isChange ? '일정 변경 요청 · ' : '새 방문 요청 · ') + nm + ' 님',
          body: [whenTxt, subOf(bk)].filter(Boolean).join(' · '),
          when: stampTxt ? ((isChange ? '변경 요청 ' : '요청 접수 ') + stampTxt) : whenTxt,
          at: String(stamp || atOf(bk)), date: date, openType: 'patient', openId: pkey });
        return;
      }
      if ((k === 'confirmed' || k === 'assigned') && date === today) {
        var rec = t.records[bk.id];
        var hasJournal = !!(rec && rec.loaded && (rec.items || []).some(function (r) { return r && r.kind === 'journal'; }));
        out.push({ id: 'today:' + bk.id, kind: 'today', ic: 'calendar', tone: 'blue',
          title: '오늘 방문 · ' + nm + ' 님',
          body: [subOf(bk), hasJournal ? '일지 작성 완료' : '일지 아직 안 씀'].filter(Boolean).join(' · '),
          when: ('오늘 ' + String(bk.time || '').trim()).trim(),
          at: atOf(bk), date: date, openType: hasJournal ? 'journal-view' : 'patient', openId: hasJournal ? bk.id : pkey });
      }
      if (k === 'completed' || k === 'done') {
        var rec2 = t.records[bk.id];
        var js = (rec2 && rec2.loaded) ? (rec2.items || []).filter(function (r) { return r && r.kind === 'journal'; }) : [];
        if (date && date >= fromDay) {
          out.push({ id: 'done:' + bk.id, kind: 'done', ic: 'check-circle', tone: 'green',
            title: '방문 완료 · ' + nm + ' 님',
            body: [js.length ? '일지 저장됨' : '일지 없음', subOf(bk)].filter(Boolean).join(' · '),
            when: whenTxt,
            at: (js.length && js[js.length - 1].at) ? String(js[js.length - 1].at) : atOf(bk), date: date,
            openType: js.length ? 'journal-view' : 'patient', openId: js.length ? bk.id : pkey });
        }
        if (rec2 && rec2.loaded) {
          (rec2.items || []).forEach(function (r) {
            if (!r || r.kind !== 'assessment') return;
            var sc = r.scores || {};
            var bits = [['pain', '통증'], ['motion', '움직임'], ['balance', '균형'], ['adl', '일상동작']]
              .filter(function (s) { return sc[s[0]] != null; })
              .map(function (s) { return s[1] + ' ' + sc[s[0]] + '/10'; });
            out.push({ id: 'eval:' + (r.id || (bk.id + ':' + (r.at || ''))), kind: 'eval', ic: 'chart', tone: 'blue',
              title: '평가 기록 저장 · ' + nm + ' 님', body: bits.join(' · ') || '평가 눈금이 저장됐어요',
              when: OPS.fmtAtShort(r.at || '') || shortDay(r.date || r.visitDate || date),
              at: String(r.at || atOf(bk)), date: String(r.date || r.visitDate || date),
              openType: 'journal-view', openId: bk.id });
          });
        }
      }
    });
    out.sort(function (a, b) { return String(b.at || '').localeCompare(String(a.at || '')) || String(a.id).localeCompare(String(b.id)); });
    return out.slice(0, 30);
  };
  OPS.tpUnreadCount = function () {
    var loc = OPS.tpLocal();
    var seen = loc.notifSeen || {};
    var n = 0;
    OPS.tpNotifications().forEach(function (x) { if (!seen[x.id]) n += 1; });
    return n;
  };
  OPS.tpMarkNotify = function (id) {
    if (!id) return;
    var loc = OPS.tpLocal();
    if (!loc.notifSeen || typeof loc.notifSeen !== 'object') loc.notifSeen = {};
    if (loc.notifSeen[id]) return;
    loc.notifSeen[id] = true;
    saveLocal();
  };
  OPS.tpReadAllNotify = function () {
    var loc = OPS.tpLocal();
    if (!loc.notifSeen || typeof loc.notifSeen !== 'object') loc.notifSeen = {};
    OPS.tpNotifications().forEach(function (x) { loc.notifSeen[x.id] = true; });
    saveLocal();
    OPS.toast('알림을 모두 읽음으로 표시했어요 · 이 기기에 저장');
    OPS.tpRender();
    if (OPS.state.sheet.open) { try { OPS.renderSheet(); } catch (e) {} }
  };
  OPS.tpLoadPatientRecords = function (patientKey, force) {
    var p = OPS.tpPatientByKey(patientKey);
    if (!p) return Promise.resolve([]);
    var ids = [];
    (p.bookings || []).forEach(function (bk) { if (bk && bk.id && ids.indexOf(bk.id) < 0) ids.push(bk.id); });
    return Promise.all(ids.map(function (id) { return OPS.tpLoadRecords(id, !!force); })).then(function () { return ids; });
  };

  /* ---------- 세션 · 요청 ---------- */
  function session() { return OPS.authSession(); }
  function tpDemo() {
    var today = OPS.todayKey();
    var d3 = addDays(today, -3), d10 = addDays(today, -10);
    return {
      bookings: [
        { id: 'BK-DEMO-T1', kind: 'booking', status: 'confirmed', name: '박○호', phoneMasked: '010-****-5678', region: '파주시 야당동', symptoms: '허리 디스크 · 오래 앉으면 통증', wishTime: '오늘 오후', passName: '4회권', passId: 'p4', dateIso: today, time: '14:00', teacher: '김하늘', receivedAt: today + 'T08:40:00+09:00', note: '' },
        { id: 'BK-DEMO-T2', kind: 'booking', status: 'received', name: '김○은', phoneMasked: '010-****-1234', region: '경기 고양시 일산동구', symptoms: '무릎 수술 후 보행·계단 불편', wishTime: '평일 오전', passName: '신규 가입 무료 평가', passId: 'eval', dateIso: today, time: '10:00', receivedAt: today + 'T09:12:00+09:00', note: '무릎 전방십자인대 수술 6주 차예요.' },
        { id: 'BK-DEMO-T3', kind: 'booking', status: 'completed', name: '이○숙', phoneMasked: '010-****-9999', region: '일산동구 백석동', symptoms: '뇌졸중 후 보행 재활', wishTime: '오전', passName: '10회권', passId: 'p10', dateIso: d3, time: '11:00', teacher: '김하늘', receivedAt: d3 + 'T08:00:00+09:00' },
        { id: 'BK-DEMO-T4', kind: 'booking', status: 'completed', name: '박○호', phoneMasked: '010-****-5678', region: '파주시 야당동', symptoms: '허리 디스크 · 오래 앉으면 통증', wishTime: '오후', passName: '4회권', passId: 'p4', dateIso: d10, time: '14:00', teacher: '김하늘', receivedAt: d10 + 'T08:00:00+09:00' }
      ],
      profile: { name: '김하늘', license: '작업치료사', career: '10년', careerYears: 10, field: '뇌졸중·신경계', districts: ['파주시'], region: '파주시', days: ['화', '목'], times: ['오전'], intro: '뇌졸중 후 일상동작 회복을 돕습니다.', status: 'approved' },
      approved: { verified: { identity: true, license: true, career: true }, insuranceChecked: false, approvedAt: today + 'T09:00:00+09:00' },
      records: {
        'BK-DEMO-T3': [{ id: 'RC-DEMO-1', bookingId: 'BK-DEMO-T3', kind: 'journal', at: d3 + 'T12:10:00+09:00', date: d3, visitDate: d3, pain: 2, condition: 4, activities: ['걷기', '계단'], note: '계단 오를 때 무릎 흔들림이 줄었어요.', nextFocus: '균형' }],
        'BK-DEMO-T1': []
      },
      chats: { 'BK-DEMO-T1': [{ id: 'CM-DEMO-1', from: 'patient', text: '오늘 14시 방문 때 준비할 게 있을까요?', at: today + 'T09:30:00+09:00' }] }
    };
  }
  OPS.tpDemo = tpDemo;

  function tpReq(method, path, params, body, opts) {
    opts = opts || {};
    if (OPS.isDemo()) { var de = new Error('DEMO_BLOCKED'); de.code = 'demo'; return Promise.reject(de); }
    var s = session() || {};
    var headers = {};
    if (s.token || s.access_token) headers['X-User-Token'] = String(s.token || s.access_token);
    if (s.phone) headers['X-User-Phone'] = OPS.digits(s.phone);
    if (body != null) headers['Content-Type'] = 'application/json';
    var qs = '';
    if (params) {
      qs = Object.keys(params).filter(function (k) { return params[k] !== undefined && params[k] !== null && params[k] !== ''; })
        .map(function (k) { return encodeURIComponent(k) + '=' + encodeURIComponent(params[k]); }).join('&');
    }
    var ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var timer = setTimeout(function () { try { if (ctrl) ctrl.abort(); } catch (e) {} }, opts.timeout || 15000);
    var init = { method: method, headers: headers, cache: 'no-store', credentials: 'omit', signal: ctrl ? ctrl.signal : undefined };
    if (body != null) init.body = JSON.stringify(body);
    var p;
    try { p = W.fetch(OPS.API + path + (qs ? '?' + qs : ''), init); } catch (e0) { p = Promise.reject(e0); }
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
  OPS.tpReq = tpReq;

  function tpErrText(code) {
    switch (String(code || '')) {
      case 'teacher_required': return '선생님·관리자만 사용할 수 있어요.';
      case 'auth_required': return '로그인이 필요해요. 다시 인증해 주세요.';
      case 'chat_locked': return '확정된 예약만 대화할 수 있어요.';
      case 'booking_not_confirmed': return '확정된 방문에만 기록을 남길 수 있어요.';
      case 'scores_required': return '평가 점수를 하나 이상 입력해 주세요.';
      case 'booking_id_required': return '예약 번호가 없어요. 목록을 새로고침해 주세요.';
      case 'not_found': return '해당 예약을 찾지 못했어요. 새로고침해 주세요.';
      case 'forbidden': return '이 예약에 접근할 수 없어요.';
      case 'text_required': return '보낼 메시지를 입력해 주세요.';
      case 'text_too_long': return '내용이 너무 길어요. 조금 줄여 주세요.';
      default: return OPS.errText(code);
    }
  }
  OPS.tpErrText = tpErrText;

  function tpSessionExpired() {
    OPS.logout();
    var g = OPS.tp.gate;
    g.step = 'phone'; g.phone = ''; g.code = ''; g.error = ''; g.notice = '로그인이 만료됐어요. 다시 인증해 주세요.'; g.resendAt = 0;
    if (g.timer) { clearInterval(g.timer); g.timer = null; }
    OPS.tp.roleOk = false; OPS.tp.roleChecked = false; OPS.tp.roleError = '';
    OPS.tp.bookings.loaded = false; OPS.tp.bookings.items = []; OPS.tp.bookings.error = '';
    OPS.tp.profile.loaded = false; OPS.tp.profile.app = null; OPS.tp.profile.approved = null; OPS.tp.profile.error = '';
    OPS.tpRender();
  }

  /* ---------- 불러오기 ---------- */
  OPS.tpLoadBookings = function (force) {
    var t = OPS.tp, s = t.bookings;
    if (s.loading && s.promise) return s.promise;
    if (s.loaded && !force) return Promise.resolve(s);
    if (OPS.isDemo()) {
      if (!s.loaded) {
        s.items = tpDemo().bookings; s.loaded = true; s.error = ''; s.loading = false;
        t.roleOk = true; t.roleChecked = true; t.roleError = '';
        OPS.tpAfterBookings();
        OPS.tpRender();
      }
      return Promise.resolve(s);
    }
    if (!session()) return Promise.resolve(s);
    s.loading = true; s.error = '';
    if (!s.items.length) OPS.tpRender();
    s.promise = tpReq('GET', '/api/bookings').then(function (x) {
      s.loading = false; s.promise = null;
      if (x.status === 200 && x.body && x.body.ok === true) {
        t.roleOk = true; t.roleChecked = true; t.roleError = '';
        s.items = Array.isArray(x.body.items) ? x.body.items.filter(function (b) { return b && typeof b === 'object'; }) : [];
        s.loaded = true; s.error = '';
        OPS.tpAfterBookings();
        OPS.tpRender();
        return s;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      if (code === 'teacher_required' || x.status === 403) {
        t.roleOk = false; t.roleChecked = true; t.roleError = 'teacher_required';
        s.loaded = true; s.error = ''; OPS.tpRender(); return s;
      }
      if (x.status === 401 || code === 'auth_required') { tpSessionExpired(); return s; }
      s.error = code; OPS.tpRender(); return s;
    }).catch(function (err) {
      s.loading = false; s.promise = null; s.error = (err && err.code) || 'network'; OPS.tpRender(); return s;
    });
    return s.promise;
  };

  OPS.tpLoadProfile = function (force) {
    var t = OPS.tp, p = t.profile;
    if (p.loading && p.promise) return p.promise;
    if (p.loaded && !force) return Promise.resolve(p);
    if (OPS.isDemo()) {
      if (!p.loaded) {
        var dm = tpDemo(); p.app = dm.profile; p.approved = dm.approved; p.loaded = true; p.error = ''; p.loading = false;
        if (t.tab === 'my' && t.roleOk) OPS.tpRender();
      }
      return Promise.resolve(p);
    }
    var s = session(); if (!s) return Promise.resolve(p);
    p.loading = true; p.error = '';
    var phone = OPS.normPhone(s.phone || '');
    var mine = tpReq('POST', '/api/intake/mine', null, { phone: phone, token: String(s.token || s.access_token || '') }).then(function (x) {
      if (x.status === 200 && x.body && x.body.ok === true) {
        var items = Array.isArray(x.body.items) ? x.body.items : [];
        var apps = items.filter(function (it) { return it && it.kind === 'teacher'; });
        apps.sort(function (a, b) { return String(b.receivedAt || '').localeCompare(String(a.receivedAt || '')); });
        p.app = apps[0] || null;
        p.loaded = true; p.error = '';
      } else if (x.status === 401) {
        p.error = 'auth_required';
      } else {
        p.error = (x.body && x.body.error) || ('http_' + x.status);
      }
      return p.app;
    }).catch(function (err) { p.error = (err && err.code) || 'network'; return null; });

    return mine.then(function (app) {
      var aid = app && app.id ? String(app.id) : '';
      var apr = Promise.resolve(null);
      if (aid) {
        apr = tpReq('GET', '/api/teachers/approved', null, null, { timeout: 10000 }).then(function (x) {
          if (x.status === 200 && x.body && x.body.ok === true && Array.isArray(x.body.items)) {
            for (var i = 0; i < x.body.items.length; i += 1) if (String(x.body.items[i].id) === aid) return x.body.items[i];
          }
          return null;
        }).catch(function () { return null; });
      } else {
        apr = tpReq('GET', '/api/teachers/approved', null, null, { timeout: 10000 }).then(function (x) {
          if (x.status === 200 && x.body && x.body.ok === true && Array.isArray(x.body.items)) {
            var nm = app && app.name ? String(app.name) : '';
            for (var i = 0; i < x.body.items.length; i += 1) if (nm && String(x.body.items[i].name) === nm) return x.body.items[i];
          }
          return null;
        }).catch(function () { return null; });
      }
      return apr.then(function (row) {
        p.approved = row || null;
        p.loading = false; p.promise = null;
        OPS.tpRender();
        return p;
      });
    });
  };

  OPS.tpLoadRecords = function (id, force) {
    if (!id) return Promise.resolve(null);
    var map = OPS.tp.records;
    var cur = map[id];
    if (cur && cur.loading) return cur.promise;
    if (cur && cur.loaded && !force) return Promise.resolve(cur);
    cur = map[id] = cur || { loaded: false, loading: false, error: '', items: [], promise: null };
    cur.loading = true; cur.error = '';
    if (OPS.isDemo()) {
      cur.items = (tpDemo().records || {})[id] || []; cur.loaded = true; cur.loading = false;
      return Promise.resolve(cur);
    }
    cur.promise = tpReq('GET', '/api/records', { bookingId: id }).then(function (x) {
      cur.loading = false; cur.promise = null;
      if (x.status === 200 && x.body && x.body.ok === true) {
        cur.items = Array.isArray(x.body.records) ? x.body.records : [];
        cur.loaded = true; cur.error = '';
      } else {
        cur.error = (x.body && x.body.error) || ('http_' + x.status);
      }
      if (OPS.state.route === 'tp-home') OPS.tpRender();
      if (OPS.state.sheet.open) { try { OPS.renderSheet(); } catch (e) {} }
      return cur;
    }).catch(function (err) {
      cur.loading = false; cur.promise = null; cur.error = (err && err.code) || 'network';
      if (OPS.state.route === 'tp-home') OPS.tpRender();
      return cur;
    });
    return cur.promise;
  };

  OPS.tpLoadChat = function (id, force) {
    if (!id) return Promise.resolve(null);
    var map = OPS.tp.chats;
    var cur = map[id];
    if (cur && cur.loading) return cur.promise;
    if (cur && cur.loaded && !force) return Promise.resolve(cur);
    cur = map[id] = cur || { loaded: false, loading: false, error: '', msgs: [], promise: null };
    cur.loading = true; cur.error = '';
    if (OPS.isDemo()) {
      cur.msgs = (tpDemo().chats || {})[id] || []; cur.loaded = true; cur.loading = false;
      return Promise.resolve(cur);
    }
    cur.promise = tpReq('GET', '/api/chat/messages', { bookingId: id }).then(function (x) {
      cur.loading = false; cur.promise = null;
      if (x.status === 200 && x.body && x.body.ok === true) {
        cur.msgs = Array.isArray(x.body.messages) ? x.body.messages : [];
        cur.loaded = true; cur.error = '';
      } else {
        cur.error = (x.body && x.body.error) || ('http_' + x.status);
      }
      if (OPS.state.sheet.open) { try { OPS.renderSheet(); } catch (e) {} }
      return cur;
    }).catch(function (err) {
      cur.loading = false; cur.promise = null; cur.error = (err && err.code) || 'network';
      if (OPS.state.sheet.open) { try { OPS.renderSheet(); } catch (e) {} }
      return cur;
    });
    return cur.promise;
  };

  OPS.tpAfterBookings = function () {
    /* 오늘·다가오는 방문(확정·방문 완료)의 기록만 미리 읽어 '작성할 일지' KPI를 실제 기록으로 센다 */
    var t = OPS.tp, items = t.bookings.items || [], today = OPS.todayKey();
    var ids = items.filter(function (bk) {
      if (!bk || !bk.id) return false;
      var k = OPS.tpStatusKey(bk);
      return (k === 'confirmed' || k === 'assigned' || k === 'completed') && String(bk.dateIso || '') >= addDays(today, -14);
    }).slice(0, 6).map(function (bk) { return bk.id; });
    ids.forEach(function (id) { if (!t.records[id]) OPS.tpLoadRecords(id); });
  };

  OPS.tpLoad = function (force) {
    if (OPS.state.route !== 'tp-home') return;
    if (!OPS.isDemo() && !session()) return;
    OPS.tpLoadBookings(force);
    OPS.tpLoadProfile(force);
  };

  OPS.tpEnter = function () {
    var t = OPS.tp;
    if (OPS.isDemo()) { t.roleOk = true; t.roleChecked = true; t.roleError = ''; OPS.tpLoad(false); return; }
    if (!session()) { t.roleChecked = false; t.roleOk = false; OPS.tpRender(); return; }
    OPS.tpLoad(false);
  };

  /* ---------- OTP 게이트 ---------- */
  function gateState() { return OPS.tp.gate; }
  function phoneValid(p) { return /^01[0-9]{8,9}$/.test(OPS.digits(p)); }
  function otpErrText(err, stage) {
    var code = String((err && err.code) || '');
    if (code === 'too_soon' || code === 'rate' || code === 'rate_limited' || code === 'phone_daily_limit' || code === 'daily_cap_reached') return '문자를 너무 자주 보냈어요. 잠시 뒤에 다시 시도해 주세요.';
    if (code === 'invalid_phone' || code === 'phone') return '이 번호로는 문자를 보낼 수 없어요. 번호를 다시 확인해 주세요.';
    if (code === 'code_mismatch') {
      var left = err && err.attemptsLeft;
      return '인증번호가 맞지 않아요. 문자를 다시 확인해 주세요.' + (left != null && left >= 0 ? ' (남은 시도 ' + left + '회)' : '');
    }
    if (code === 'code_expired' || code === 'no_code') return '인증번호가 만료됐어요. 다시 받기를 눌러 주세요.';
    if (code === 'too_many_attempts') return '인증번호를 여러 번 틀렸어요. 잠시 뒤 인증번호를 다시 받아 주세요.';
    if (code === 'network' || code === 'timeout') return '인터넷 연결을 확인하고 다시 시도해 주세요.';
    if (stage === 'send') return '지금은 문자를 보내지 못했어요. 잠시 뒤 다시 시도해 주세요.';
    return '인증을 마치지 못했어요. 잠시 뒤에 다시 시도해 주세요.';
  }
  OPS.tpGateReset = function (notice) {
    var g = gateState();
    if (g.timer) { clearInterval(g.timer); g.timer = null; }
    g.step = 'phone'; g.phone = ''; g.code = ''; g.sending = false; g.verifying = false;
    g.error = ''; g.notice = notice || ''; g.resendAt = 0;
  };

  function tpGateHtml() {
    var g = gateState();
    var demo = OPS.isDemo();
    var notice = g.notice || '';
    var brand = '<div class="op-gate-brand"><img src="assets/logo-180.png" alt="" width="30" height="30"><span>똑똑<em>쌤</em></span></div>';
    var head = ''
      + '<div class="op-gate-ic tp-gate-ic" aria-hidden="true">' + icon('user', { size: 30 }) + '</div>'
      + '<p class="op-eyebrow">똑똑쌤 선생님</p>'
      + '<h1 id="tpGateTitle">선생님으로<br>로그인해요</h1>'
      + '<p class="lead">선생님 지원서에 등록한 휴대폰 번호로 문자 인증을 하면 오늘 · 일정 · 환자 · 정산 · 내 정보를 열 수 있어요.</p>';
    var body = '';
    if (g.step === 'phone') {
      body = '<div class="op-gate-form">'
        + '<div class="op-field"><label for="tpGatePhone">휴대폰 번호</label>'
        + '<input id="tpGatePhone" type="tel" inputmode="numeric" autocomplete="tel" maxlength="13" placeholder="010-0000-0000" aria-label="선생님 휴대폰 번호" value="' + esc(OPS.fmtPhoneInput(g.phone)) + '"></div>'
        + '<button class="btn" type="button" id="tpGateSend"' + (g.sending ? ' disabled aria-busy="true"' : (phoneValid(g.phone) ? '' : ' disabled')) + '>' + (g.sending ? '인증번호 보내는 중…' : '인증번호 받기') + '</button>'
        + '</div>';
    } else {
      var digits = String(g.code || '');
      var boxes = '';
      for (var i = 0; i < 6; i += 1) {
        boxes += '<input type="text" inputmode="numeric" maxlength="1" autocomplete="' + (i === 0 ? 'one-time-code' : 'off') + '" enterkeyhint="' + (i === 5 ? 'done' : 'next') + '" spellcheck="false" data-tp-otp="' + i + '" aria-label="인증번호 ' + (i + 1) + '번째 자리" value="' + esc(digits.charAt(i) || '') + '">';
      }
      body = '<div class="op-gate-form">'
        + '<p class="lead" style="margin:0 0 12px">' + esc(OPS.fmtPhone(g.phone)) + ' 번호로 보낸 6자리를 입력해 주세요.</p>'
        + '<div class="op-otp-row" id="tpOtpRow" role="group" aria-label="인증번호 6자리">' + boxes + '</div>'
        + '<div class="resend"><span id="tpGateResend">문자를 받지 못했나요?</span>'
        + '<button type="button" id="tpGateResendBtn">다시 받기</button></div>'
        + '<button class="btn" type="button" id="tpGateVerify"' + (g.verifying ? ' disabled aria-busy="true"' : (digits.length === 6 ? '' : ' disabled')) + '>' + (g.verifying ? '확인 중…' : '확인') + '</button>'
        + '</div>';
    }
    var err = g.error ? '<p class="gate-err" role="alert" id="tpGateErr">' + esc(g.error) + '</p>' : '';
    var note = notice ? '<p class="gate-ok" role="status">' + esc(notice) + '</p>' : '';
    var links = g.step === 'otp'
      ? '<div class="gate-links"><button type="button" id="tpGateBack">번호 다시 입력</button></div>'
      : '<div class="gate-links"><a href="index.html?v=257">환자 앱으로 가기</a><span aria-hidden="true">·</span><a href="#screen=admin">운영 콘솔</a></div>';
    return '<section class="op-gate tp-gate" aria-labelledby="tpGateTitle">'
      + brand + head + note + err + body + links
      + '<div class="op-gate-foot">'
      + (demo ? '<p><b>시연용 미리보기</b> · 실제 문자 인증과 서버 전송을 하지 않아요.</p>'
        : '<p>선생님 지원서에 등록한 번호로만 열려요. 지원 전이면 <a href="index.html?v=257#/apply">선생님 지원서</a>를 먼저 접수해 주세요.</p>')
      + '</div></section>';
  }
  OPS.tpGateHtml = tpGateHtml;

  function tpGateBind() {
    var g = gateState();
    var phoneEl = D.getElementById('tpGatePhone');
    var sendEl = D.getElementById('tpGateSend');
    if (phoneEl) {
      phoneEl.addEventListener('input', function () {
        var fmt = OPS.fmtPhoneInput(phoneEl.value);
        if (phoneEl.value !== fmt) phoneEl.value = fmt;
        g.phone = OPS.digits(fmt);
        if (sendEl) sendEl.disabled = !!g.sending || !phoneValid(g.phone);
      });
      phoneEl.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); OPS.tpGateSend(); }
      });
    }
    if (sendEl) sendEl.addEventListener('click', function () { OPS.tpGateSend(); });
    var backEl = D.getElementById('tpGateBack');
    if (backEl) backEl.addEventListener('click', function () {
      var gg = gateState();
      if (gg.timer) { clearInterval(gg.timer); gg.timer = null; }
      gg.step = 'phone'; gg.code = ''; gg.error = ''; OPS.tpRender();
    });
    var row = D.getElementById('tpOtpRow');
    if (row) {
      var inputs = Array.prototype.slice.call(row.querySelectorAll('input'));
      var collect = function () { return inputs.map(function (el) { return OPS.digits(el.value).slice(0, 1); }).join(''); };
      var syncVerify = function () {
        g.code = collect();
        var btn = D.getElementById('tpGateVerify');
        if (btn) btn.disabled = !!g.verifying || g.code.length !== 6;
      };
      inputs.forEach(function (el, idx) {
        el.addEventListener('input', function () {
          var v = OPS.digits(el.value);
          el.value = v ? v.slice(-1) : '';
          if (v && idx < 5) { try { inputs[idx + 1].focus(); } catch (e) {} }
          syncVerify();
        });
        el.addEventListener('keydown', function (e) {
          if (e.key === 'Backspace' && !el.value && idx > 0) { try { inputs[idx - 1].focus(); } catch (e2) {} }
          if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); g.code = collect(); OPS.tpGateVerify(); }
        });
        el.addEventListener('paste', function (e) {
          var txt = '';
          try { txt = (e.clipboardData || window.clipboardData).getData('text') || ''; } catch (e3) {}
          var d = OPS.digits(txt).slice(0, 6);
          if (!d) return;
          e.preventDefault();
          for (var k = 0; k < 6; k += 1) inputs[k].value = d.charAt(k) || '';
          g.code = collect(); syncVerify();
          try { inputs[Math.min(5, d.length - 1)].focus(); } catch (e4) {}
        });
      });
      var firstEmpty = inputs.filter(function (el) { return !el.value; })[0];
      try { (firstEmpty || inputs[5]).focus(); } catch (e5) {}
      g.code = collect();
      var verifyEl = D.getElementById('tpGateVerify');
      if (verifyEl) verifyEl.addEventListener('click', function () { g.code = collect(); OPS.tpGateVerify(); });
      var reEl = D.getElementById('tpGateResendBtn');
      if (reEl) reEl.addEventListener('click', function () { OPS.tpGateSend(true); });
      if (g.timer) { clearInterval(g.timer); g.timer = null; }
      var tick = function () {
        var txt = D.getElementById('tpGateResend');
        var btn = D.getElementById('tpGateResendBtn');
        if (!txt || !btn) { if (g.timer) { clearInterval(g.timer); g.timer = null; } return; }
        var left = Math.max(0, Math.ceil((g.resendAt - Date.now()) / 1000));
        if (left > 0) { txt.textContent = '다시 받기까지 ' + left + '초'; btn.disabled = true; }
        else { txt.textContent = '문자를 받지 못했나요?'; btn.disabled = !!g.sending; if (g.timer) { clearInterval(g.timer); g.timer = null; } }
      };
      tick();
      if (g.resendAt > Date.now()) g.timer = setInterval(tick, 500);
    }
  }
  OPS.tpGateBind = tpGateBind;

  OPS.tpGateSend = function (isResend) {
    var g = gateState();
    if (g.sending) return;
    var phone = OPS.normPhone(g.phone);
    if (!phoneValid(phone)) { g.error = '휴대폰 번호를 다시 확인해 주세요.'; OPS.tpRender(); return; }
    if (OPS.isDemo()) { g.error = '시연 모드예요. 실제 문자 인증을 보내지 않아요.'; OPS.tpRender(); return; }
    g.sending = true; g.error = '';
    OPS.tpRender();
    tpReq('POST', '/api/otp/send', null, { phone: phone }, { noAuth: true }).then(function (x) {
      g.sending = false;
      if (x.status === 200 && x.body && x.body.ok !== false) {
        g.step = 'otp'; g.code = ''; g.phone = phone; g.error = '';
        g.notice = isResend ? '인증번호를 다시 보냈어요.' : '';
        g.resendAt = Date.now() + 30000;
        OPS.tpRender(); return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      g.error = otpErrText({ code: code, attemptsLeft: x.body && x.body.attempts_left }, 'send');
      OPS.tpRender();
    }).catch(function (err) {
      g.sending = false; g.error = otpErrText({ code: (err && err.code) || 'network' }, 'send'); OPS.tpRender();
    });
  };

  OPS.tpGateVerify = function () {
    var g = gateState();
    if (g.verifying) return;
    var code = OPS.digits(g.code);
    if (code.length !== 6) { g.error = '인증번호 6자리를 입력해 주세요.'; OPS.tpRender(); return; }
    if (OPS.isDemo()) { g.error = '시연 모드예요. 실제 인증을 하지 않아요.'; OPS.tpRender(); return; }
    var phone = OPS.normPhone(g.phone);
    g.verifying = true; g.error = ''; g.notice = '';
    OPS.tpRender();
    tpReq('POST', '/api/otp/verify', null, { phone: phone, code: code }, { noAuth: true }).then(function (x) {
      g.verifying = false;
      var d = x.body || {};
      if (x.status === 200 && d.ok !== false && d.verified === true) {
        try { OPS.saveLogin(d, phone); } catch (e) { g.error = '로그인 세션을 저장하지 못했어요. 다시 시도해 주세요.'; OPS.tpRender(); return; }
        g.code = ''; g.error = ''; g.notice = '';
        if (g.timer) { clearInterval(g.timer); g.timer = null; }
        OPS.tp.roleChecked = false; OPS.tp.roleOk = false; OPS.tp.roleError = '';
        OPS.tp.bookings.loaded = false; OPS.tp.bookings.items = []; OPS.tp.bookings.error = '';
        OPS.tp.profile.loaded = false; OPS.tp.profile.app = null; OPS.tp.profile.approved = null; OPS.tp.profile.error = '';
        OPS.tpRender();
        OPS.tpLoad(true);
        return;
      }
      var e = { code: (d.error || ('http_' + x.status)), attemptsLeft: d.attempts_left };
      if (x.status !== 200 && !d.error) e.code = 'server';
      g.error = otpErrText(e, 'verify');
      OPS.tpRender();
    }).catch(function (err) {
      g.verifying = false; g.error = otpErrText({ code: (err && err.code) || 'network' }, 'verify'); OPS.tpRender();
    });
  };

  /* ---------- 공통 조각 ---------- */
  function tpBellHtml() {
    if (!OPS.tp.roleOk) return '';
    var n = OPS.tpUnreadCount ? OPS.tpUnreadCount() : 0;
    return '<button class="iconbtn tp-bell" type="button" data-tp-open="notify" aria-label="알림함' + (n ? ' · 새 알림 ' + n + '개' : '') + '">'
      + icon('bell', { size: 22 }) + (n ? '<span class="tp-bell-dot" aria-hidden="true">' + (n > 9 ? '9+' : n) + '</span>' : '') + '</button>';
  }
  function tpHead(title, sub, opts) {
    opts = opts || {};
    var refresh = opts.refresh ? '<button class="iconbtn" type="button" data-tp-act="refresh" aria-label="새로고침"' + (opts.loading ? ' aria-busy="true"' : '') + '>' + icon('refresh', { size: 22 }) + '</button>' : '';
    return '<header class="op-head"><div class="op-head-txt">'
      + '<p class="op-eyebrow">똑똑쌤 선생님</p>'
      + '<h1>' + esc(title) + '</h1>'
      + (sub ? '<p class="op-sub">' + esc(sub) + '</p>' : '')
      + '</div><div class="op-head-actions">' + tpBellHtml() + refresh + '</div></header>';
  }
  function tpInitial(name) { var s = String(name || '').replace(/\s+/g, ''); return s ? s.charAt(0) : '선'; }
  function snippet(s, max) {
    var t = String(s || '').replace(/\s+/g, ' ').trim();
    if (t.length > max) t = t.slice(0, max - 1) + '…';
    return t;
  }
  function tpLoadingHtml() {
    return '<div class="op-loading" role="status" aria-live="polite"><i></i><i></i><i></i><p>서버에서 불러오는 중이에요</p></div>';
  }
  function tpErrorHtml(code) {
    return '<div class="op-error" role="alert"><div class="e-ic">' + icon('alert', { size: 22 }) + '</div>'
      + '<b>불러오지 못했어요</b><p>' + esc(tpErrText(code || 'network')) + '</p>'
      + '<button class="btn" type="button" data-tp-act="refresh">다시 시도</button></div>';
  }
  function tpBannerHtml() {
    if (!OPS.tp.bookings.error) return '';
    return '<div class="op-banner" role="alert">' + icon('alert', { size: 18 })
      + '<span>새로고침하지 못했어요. ' + esc(tpErrText(OPS.tp.bookings.error)) + '</span>'
      + '<button type="button" data-tp-act="refresh">다시 시도</button></div>';
  }
  function tpDemoNote() {
    if (!OPS.isDemo()) return '';
    return '<div class="op-demo-note" role="note"><b>시연용 예시</b><span>실제 서버·문자에 연결되지 않아요.</span></div>';
  }

  /* ---------- 탭바 ---------- */
  function tpTabbarHtml(cur) {
    var st = OPS.tp;
    var pendingN = 0;
    if (st.bookings.loaded) pendingN = OPS.tpDerived().pending.length;
    return TP_TABS.map(function (key) {
      var m = TP_TAB_META[key];
      var badge = key === 'today' && pendingN > 0 ? '<b class="tab-badge">' + (pendingN > 99 ? '99+' : pendingN) + '</b>' : '';
      return '<button class="tab" type="button" role="tab" data-tp-tab="' + key + '" aria-selected="' + (cur === key ? 'true' : 'false') + '" aria-label="' + m.label + '">'
        + icon(m.ic, { size: 24 }) + '<span>' + m.label + '</span>' + badge + '</button>';
    }).join('');
  }

  /* ---------- 1) 오늘 ---------- */
  function visitSubText(bk) {
    var bits = [];
    if (bk.passName) bits.push(bk.passName);
    if (bk.region) bits.push(bk.region);
    var sn = snippet(bk.symptoms || '', 36);
    if (sn) bits.push(sn);
    return bits.join(' · ') || '—';
  }
  function tpVisitCard(bk) {
    var k = OPS.tpStatusKey(bk), sm = OPS.tpStatusMeta(k);
    var loc = OPS.tpLocal();
    var started = loc.visits[bk.id] === 'started';
    var when = (bk.time || '') + (bk.dateIso && bk.dateIso !== OPS.todayKey() ? ' · ' + shortDay(bk.dateIso) : '');
    var acts = '';
    if (k === 'completed' || k === 'done') {
      acts = '<button class="tp-btn" type="button" data-tp-open="journal-view" data-tp-id="' + esc(bk.id) + '">' + icon('doc', { size: 16 }) + '일지 보기</button>'
        + '<button class="tp-btn" type="button" data-tp-open="patient" data-tp-id="' + esc(OPS.tpPatientKey(bk)) + '">환자 상세</button>';
    } else if (started) {
      acts = '<button class="tp-btn pri" type="button" data-tp-open="journal" data-tp-id="' + esc(bk.id) + '">' + icon('doc', { size: 16 }) + '2분 일지 쓰기</button>'
        + '<button class="tp-btn" type="button" data-tp-open="patient" data-tp-id="' + esc(OPS.tpPatientKey(bk)) + '">환자 상세</button>';
    } else {
      acts = '<button class="tp-btn pri" type="button" data-tp-act="visit-start" data-id="' + esc(bk.id) + '">' + icon('check', { size: 16 }) + '방문 시작</button>'
        + '<button class="tp-btn" type="button" data-tp-open="patient" data-tp-id="' + esc(OPS.tpPatientKey(bk)) + '">환자 상세</button>';
    }
    return '<div class="tp-vcard" data-booking="' + esc(bk.id) + '">'
      + '<div class="tp-vtop"><b class="tp-vtime">' + esc(when || '시간 미정') + '</b>'
      + '<button class="tp-vname" type="button" data-tp-open="patient" data-tp-id="' + esc(OPS.tpPatientKey(bk)) + '">' + esc(bk.name || '이름 없음') + ' 님</button>'
      + '<span class="op-status ' + sm.cls + '">' + esc(started && k !== 'completed' ? '방문 중' : sm.label) + '</span></div>'
      + '<p class="tp-vsub">' + esc(visitSubText(bk)) + '</p>'
      + '<div class="tp-acts">' + acts + '</div></div>';
  }
  function tpReqCard(bk) {
    var sm = OPS.tpStatusMeta(OPS.tpStatusKey(bk));
    var when = [bk.dateIso ? shortDay(bk.dateIso) + ' ' + (bk.time || '') : '', bk.wishTime || ''].filter(Boolean).join(' · ');
    return '<div class="tp-vcard is-req" data-booking="' + esc(bk.id) + '">'
      + '<div class="tp-vtop"><span class="op-chip is-consult">요청</span>'
      + '<button class="tp-vname" type="button" data-tp-open="patient" data-tp-id="' + esc(OPS.tpPatientKey(bk)) + '">' + esc(bk.name || '이름 없음') + ' 님</button>'
      + '<span class="op-status ' + sm.cls + '">' + esc(sm.label) + '</span></div>'
      + '<p class="tp-vsub">' + esc(visitSubText(bk)) + (when ? '<span class="tp-vwhen">' + esc(when) + '</span>' : '') + '</p>'
      + '<div class="tp-acts">'
      + '<button class="tp-btn pri" type="button" data-tp-act="accept" data-id="' + esc(bk.id) + '">' + icon('check', { size: 16 }) + '수락</button>'
      + '<button class="tp-btn" type="button" data-tp-act="reject" data-id="' + esc(bk.id) + '">거절</button>'
      + '</div></div>';
  }

  function tpTodayHtml() {
    var t = OPS.tp;
    var s = t.bookings;
    var d = OPS.tpDerived();
    var loading = s.loading && !s.items.length;
    var err = s.error && !s.items.length ? s.error : '';
    var html = tpHead('오늘', OPS.todayLabel(), { refresh: true, loading: s.loading });
    html += tpDemoNote();
    html += tpBannerHtml();
    if (t.roleChecked && !t.roleOk && t.roleError === 'teacher_required') return html + tpNotTeacherHtml();
    if (loading) { html += tpLoadingHtml(); return html; }
    if (err) { html += tpErrorHtml(err); return html; }

    var pill = OPS.isDemo() ? '<span class="op-pill is-blue">시연 예시</span>' : (s.error ? '<span class="op-pill is-warn">일부 미연결</span>' : '<span class="op-pill is-blue">실서버 기준</span>');
    var kv = function (n, warn) { return '<span class="k-val' + (n ? (warn ? ' is-warn' : '') : '') + '">' + esc(String(n)) + '</span>'; };
    var amtTxt = d.completedThisMonth.length ? (Math.round(d.monthAmount / 10000) + '만원') : '0원';
    html += '<section class="op-sec" aria-label="오늘 요약"><div class="op-kpi-card">'
      + '<div class="op-kpi-head"><b>오늘 요약</b>' + pill + '</div>'
      + '<div class="op-kpi">'
      + '<div class="cell">' + kv(d.todayVisits.length, false) + '<span class="k-label">오늘 방문</span></div>'
      + '<div class="cell">' + kv(d.pending.length, true) + '<span class="k-label">대기 요청</span></div>'
      + '<div class="cell">' + kv(d.needsJournal, true) + '<span class="k-label">작성할 일지</span></div>'
      + '<div class="cell"><span class="k-val' + (d.completedThisMonth.length ? '' : '') + '">' + esc(amtTxt) + '</span><span class="k-label">이번 달 정산</span></div>'
      + '</div></div>'
      + '<p class="tp-kpinote">이번 달 정산은 방문 완료 ' + d.completedThisMonth.length + '회 × 회당 70,000원 기준 예정 금액 · 서버 정산 원장 연동 준비 중</p>'
      + '</section>';

    /* 오늘 방문 */
    html += '<section class="op-sec" aria-label="오늘 방문">'
      + '<div class="op-sec-label"><span>오늘 방문</span><span class="cnt">' + d.todayVisits.length + '건</span></div>';
    if (d.todayVisits.length) html += '<div class="tp-list">' + d.todayVisits.map(tpVisitCard).join('') + '</div>';
    else html += '<div class="op-empty"><div class="e-ic">' + icon('calendar', { size: 24 }) + '</div><b>오늘 예정된 방문이 없어요</b><p>일정 탭에서 날짜를 골라 방문을 확인해 보세요.</p></div>';
    html += '</section>';

    /* 대기 요청 */
    html += '<section class="op-sec" aria-label="대기 요청">'
      + '<div class="op-sec-label"><span>대기 요청</span><span class="cnt">' + d.pending.length + '건</span></div>';
    if (d.pending.length) html += '<div class="tp-list">' + d.pending.map(tpReqCard).join('') + '</div>';
    else html += '<div class="op-empty"><div class="e-ic">' + icon('bell', { size: 24 }) + '</div><b>대기 중인 방문 요청이 없어요</b><p>새 방문 요청이 들어오면 여기에 표시돼요.</p></div>';
    html += '<p class="tp-hint">수락·거절은 서버 일정 원장 연동 전까지 이 기기에 저장돼요.</p></section>';

    /* 바로 가기 */
    html += '<section class="op-sec" aria-label="바로 가기"><div class="tp-links">'
      + '<a class="tp-link" href="index.html?v=257">' + icon('home', { size: 18 }) + '<span>환자 앱</span></a>'
      + '<a class="tp-link" href="#screen=admin">' + icon('shield', { size: 18 }) + '<span>운영 콘솔</span></a>'
      + '</div></section>';
    return html;
  }

  /* ---------- 2) 일정 ---------- */
  function monthBookings(mk) {
    var items = (OPS.tp.bookings.items || []);
    var out = {};
    items.forEach(function (bk) {
      if (!bk || !bk.dateIso) return;
      if (monthOf(bk.dateIso) !== mk) return;
      var k = OPS.tpStatusKey(bk);
      if (k === 'canceled' || k === 'no_show' || k === 'declined') return;
      if (!out[bk.dateIso]) out[bk.dateIso] = { visit: 0, req: 0, items: [] };
      if (isPendingKey(k)) out[bk.dateIso].req += 1; else out[bk.dateIso].visit += 1;
      out[bk.dateIso].items.push(bk);
    });
    return out;
  }
  function calendarHtml() {
    var t = OPS.tp;
    var today = OPS.todayKey();
    if (!t.month) t.month = monthOf(today);
    if (!t.selDay) t.selDay = today;
    var mk = t.month;
    var y = Number(mk.slice(0, 4)), m = Number(mk.slice(5, 7));
    var map = monthBookings(mk);
    var loc = OPS.tpLocal();
    var startDow = new Date(y, m - 1, 1).getDay();
    var total = daysInMonth(y, m);
    var cells = '';
    for (var i = 0; i < startDow; i += 1) cells += '<span class="tp-cal-empty" aria-hidden="true"></span>';
    for (var d = 1; d <= total; d += 1) {
      var key = keyOf(y, m, d);
      var info = map[key] || { visit: 0, req: 0, items: [] };
      var ds = loc.dayStatus[key] || '';
      var isSel = key === t.selDay;
      var isToday = key === today;
      var dots = '';
      if (info.visit) dots += '<i class="is-book"></i>';
      if (info.req) dots += '<i class="is-req"></i>';
      if (ds === 'closed') dots += '<i class="is-off"></i>';
      if (ds === 'exception') dots += '<i class="is-exc"></i>';
      var aria = (m) + '월 ' + d + '일 ' + WEEK[new Date(y, m - 1, d).getDay()] + '요일'
        + (info.visit ? ' · 예약 ' + info.visit : '') + (info.req ? ' · 요청 ' + info.req : '') + (ds === 'closed' ? ' · 마감' : (ds === 'exception' ? ' · 예외일' : ''));
      cells += '<button class="tp-cal-day' + (isSel ? ' is-sel' : '') + (isToday ? ' is-today' : '') + (ds ? ' is-' + ds : '') + '" type="button" data-tp-day="' + key + '" aria-pressed="' + (isSel ? 'true' : 'false') + '" aria-label="' + esc(aria) + '">'
        + '<span class="tp-cal-num">' + d + '</span><span class="tp-cal-dots" aria-hidden="true">' + dots + '</span></button>';
    }
    var trail = (startDow + total) % 7;
    if (trail) for (var k2 = 0; k2 < 7 - trail; k2 += 1) cells += '<span class="tp-cal-empty" aria-hidden="true"></span>';
    return '<section class="tp-cal" aria-label="월간 일정 달력">'
      + '<div class="tp-cal-head">'
      + '<button class="tp-cal-nav" type="button" data-tp-month="-1" aria-label="이전 달">' + icon('chev-left', { size: 20 }) + '</button>'
      + '<b class="tp-cal-title" id="tpCalTitle">' + esc(monthLabel(mk)) + '</b>'
      + '<button class="tp-cal-nav" type="button" data-tp-month="1" aria-label="다음 달">' + icon('chev-right', { size: 20 }) + '</button>'
      + '<button class="tp-cal-today" type="button" data-tp-act="cal-today">오늘</button>'
      + '</div>'
      + '<div class="tp-cal-week" aria-hidden="true">' + WEEK.map(function (w, i) { return '<span' + (i === 0 ? ' class="is-sun"' : '') + '>' + w + '</span>'; }).join('') + '</div>'
      + '<div class="tp-cal-grid" role="grid" aria-label="월간 예약 달력">' + cells + '</div>'
      + '<div class="tp-cal-legend" aria-hidden="true"><span><i class="is-book"></i>예약</span><span><i class="is-req"></i>요청</span><span><i class="is-off"></i>마감</span><span><i class="is-exc"></i>예외일</span></div>'
      + '</section>';
  }
  function dayDetailHtml() {
    var t = OPS.tp;
    var day = t.selDay || OPS.todayKey();
    var map = monthBookings(monthOf(day));
    var info = map[day] || { visit: 0, req: 0, items: [] };
    var loc = OPS.tpLocal();
    var ds = loc.dayStatus[day] || '';
    var items = info.items.slice().sort(function (a, b) { return String(a.time || '').localeCompare(String(b.time || '')); });
    var html = '<section class="op-sec" aria-label="선택한 날짜 일정"><div class="tp-daycard">'
      + '<div class="tp-daycard-head"><b id="tpCalDayTitle">' + esc(dayLabel(day)) + (day === OPS.todayKey() ? ' · 오늘' : '') + '</b>'
      + '<span class="tp-cal-cnt">' + (items.length ? ('예약 ' + info.visit + ' · 요청 ' + info.req) : '일정 없음') + '</span></div>';
    if (items.length) {
      html += '<div class="tp-daylist">' + items.map(function (bk) {
        var k = OPS.tpStatusKey(bk), sm = OPS.tpStatusMeta(k);
        var started = loc.visits[bk.id] === 'started';
        var acts = '';
        if (isPendingKey(k)) {
          acts = '<button class="tp-btn pri" type="button" data-tp-act="accept" data-id="' + esc(bk.id) + '">' + icon('check', { size: 16 }) + '수락</button>'
            + '<button class="tp-btn" type="button" data-tp-act="reject" data-id="' + esc(bk.id) + '">거절</button>';
        } else if (k === 'completed' || k === 'done') {
          acts = '<button class="tp-btn" type="button" data-tp-open="journal-view" data-tp-id="' + esc(bk.id) + '">' + icon('doc', { size: 16 }) + '일지 보기</button>';
        } else if (started) {
          acts = '<button class="tp-btn pri" type="button" data-tp-open="journal" data-tp-id="' + esc(bk.id) + '">' + icon('doc', { size: 16 }) + '2분 일지 쓰기</button>'
            + '<button class="tp-btn" type="button" data-tp-open="patient" data-tp-id="' + esc(OPS.tpPatientKey(bk)) + '">환자 상세</button>';
        } else {
          acts = '<button class="tp-btn pri" type="button" data-tp-act="visit-start" data-id="' + esc(bk.id) + '">' + icon('check', { size: 16 }) + '방문 시작</button>'
            + '<button class="tp-btn" type="button" data-tp-open="patient" data-tp-id="' + esc(OPS.tpPatientKey(bk)) + '">환자 상세</button>';
        }
        return '<div class="tp-vrow" data-booking="' + esc(bk.id) + '">'
          + '<div class="tp-vtop"><b class="tp-vtime">' + esc(bk.time || '시간 미정') + '</b>'
          + '<button class="tp-vname" type="button" data-tp-open="patient" data-tp-id="' + esc(OPS.tpPatientKey(bk)) + '">' + esc(bk.name || '이름 없음') + ' 님</button>'
          + '<span class="op-status ' + sm.cls + '">' + esc(started && k !== 'completed' ? '방문 중' : sm.label) + '</span></div>'
          + '<p class="tp-vsub">' + esc(visitSubText(bk)) + '</p>'
          + '<div class="tp-acts">' + acts + '</div></div>';
      }).join('') + '</div>';
    } else {
      html += '<div class="tp-dayempty">이 날은 예약·요청이 없어요</div>';
    }
    html += '<div class="tp-dayops">'
      + '<button class="tp-btn' + (ds === 'closed' ? ' pri' : '') + '" type="button" data-tp-act="day-closed" data-date="' + esc(day) + '" aria-pressed="' + (ds === 'closed' ? 'true' : 'false') + '">' + icon('lock', { size: 15 }) + '이 날 마감</button>'
      + '<button class="tp-btn' + (ds === 'exception' ? ' pri' : '') + '" type="button" data-tp-act="day-exception" data-date="' + esc(day) + '" aria-pressed="' + (ds === 'exception' ? 'true' : 'false') + '">' + icon('info', { size: 15 }) + '예외일</button>'
      + '</div>'
      + '<p class="tp-hint">마감·예외일은 이 기기에 저장돼요 · 서버 일정 원장 연동 준비 중</p>'
      + '</div></section>';
    return html;
  }
  function tpRegularOf() {
    var loc = OPS.tpLocal();
    if (loc.regular && (loc.regular.days || loc.regular.times)) return loc.regular;
    var app = OPS.tp.profile.app || {};
    return { days: Array.isArray(app.days) ? app.days : [], times: Array.isArray(app.times) ? app.times : [] };
  }
  OPS.tpRegularOf = tpRegularOf;
  function regularHtml() {
    var rg = tpRegularOf();
    var days = rg.days || [], times = rg.times || [];
    var html = '<section class="op-sec" aria-label="정기 스케줄">'
      + '<div class="op-sec-label"><span>정기 스케줄</span><button class="tp-linkbtn" type="button" data-tp-act="regular-open">편집</button></div>'
      + '<div class="tp-card tp-regular">';
    if (!days.length && !times.length) {
      html += '<p class="tp-empty-line">등록된 정기 스케줄이 없어요. 편집을 눌러 요일·시간대를 정해 보세요.</p>';
    } else {
      html += '<div class="tp-regrow"><span class="tp-regk">요일</span><span class="tp-regv">' + (days.length ? days.map(function (d) { return '<span class="tp-chipbtn is-on" aria-hidden="true">' + esc(d) + '</span>'; }).join('') : '—') + '</span></div>'
        + '<div class="tp-regrow"><span class="tp-regk">시간대</span><span class="tp-regv">' + (times.length ? times.map(function (t) { return '<span class="tp-chipbtn is-on" aria-hidden="true">' + esc(t) + '</span>'; }).join('') : '—') + '</span></div>';
    }
    html += '<p class="tp-hint">서버 스케줄 연동 준비 중 · 이 기기에 저장돼요</p></div></section>';
    return html;
  }

  function tpScheduleHtml() {
    var t = OPS.tp;
    var s = t.bookings;
    var d = OPS.tpDerived();
    var loading = s.loading && !s.items.length;
    var err = s.error && !s.items.length ? s.error : '';
    var html = tpHead('일정', '달력에서 예약·요청을 확인하고 수락·방문·마감을 처리해요', { refresh: true, loading: s.loading });
    html += tpDemoNote();
    html += tpBannerHtml();
    if (t.roleChecked && !t.roleOk && t.roleError === 'teacher_required') return html + tpNotTeacherHtml();
    if (loading) { html += tpLoadingHtml(); return html; }
    if (err) { html += tpErrorHtml(err); return html; }
    html += '<section class="op-sec" aria-label="월간 달력">' + calendarHtml() + '</section>';
    html += dayDetailHtml();
    if (d.undated.length) {
      html += '<section class="op-sec" aria-label="날짜 미정 요청"><div class="op-sec-label"><span>날짜 미정 요청</span><span class="cnt">' + d.undated.length + '건</span></div>'
        + '<div class="tp-list">' + d.undated.map(tpReqCard).join('') + '</div></section>';
    }
    html += regularHtml();
    return html;
  }

  /* ---------- 3) 환자 ---------- */
  function tpPatientsHtml() {
    var t = OPS.tp;
    var s = t.bookings;
    var loading = s.loading && !s.items.length;
    var err = s.error && !s.items.length ? s.error : '';
    var patients = OPS.tpPatients();
    var sub = patients.length ? ('담당 환자 ' + patients.length + '명') : '담당 환자 목록';
    var html = tpHead('환자', sub, { refresh: true, loading: s.loading });
    html += tpDemoNote();
    html += tpBannerHtml();
    if (t.roleChecked && !t.roleOk && t.roleError === 'teacher_required') return html + tpNotTeacherHtml();
    if (loading) { html += tpLoadingHtml(); return html; }
    if (err) { html += tpErrorHtml(err); return html; }
    if (!patients.length) {
      html += '<section class="op-sec"><div class="op-empty"><div class="e-ic">' + icon('people', { size: 24 }) + '</div>'
        + '<b>담당 환자가 아직 없어요</b><p>운영 콘솔에서 선생님이 배정되면 환자 목록에 표시돼요.</p></div></section>';
      return html;
    }
    html += '<section class="op-sec" aria-label="환자 목록"><div class="op-list">' + patients.map(function (p) {
      var nextTxt = p.next ? ('다음 방문 ' + shortDay(p.next.dateIso) + ' ' + (p.next.time || '')) : (p.done ? ('방문 완료 ' + p.done + '회') : '예정된 방문 없음');
      return '<button class="op-row tp-prow" type="button" data-tp-open="patient" data-tp-id="' + esc(p.key) + '" aria-label="' + esc(p.name + ' 환자 상세') + '">'
        + '<span class="tp-pav" aria-hidden="true">' + esc(tpInitial(p.name)) + '</span>'
        + '<span class="tp-pbody"><span class="r-top"><span class="r-name">' + esc(p.name) + ' 님</span>'
        + (p.next ? '<span class="op-status is-blue">다음 방문</span>' : '')
        + '</span><span class="r-line">' + esc([p.passName, p.region, '방문 ' + p.total + '회'].filter(Boolean).join(' · ')) + '</span>'
        + '<span class="r-meta">' + esc(nextTxt) + '</span></span>'
        + '<span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>';
    }).join('') + '</div></section>';
    return html;
  }

  /* ---------- 4) 정산 ---------- */
  function tpSettleHtml() {
    var t = OPS.tp;
    var s = t.bookings;
    var loading = s.loading && !s.items.length;
    var err = s.error && !s.items.length ? s.error : '';
    var d = OPS.tpDerived();
    var html = tpHead('정산', '이번 달 방문 완료 기준 · 회당 70,000원', { refresh: true, loading: s.loading });
    html += tpDemoNote();
    html += tpBannerHtml();
    if (t.roleChecked && !t.roleOk && t.roleError === 'teacher_required') return html + tpNotTeacherHtml();
    if (loading) { html += tpLoadingHtml(); return html; }
    if (err) { html += tpErrorHtml(err); return html; }
    var amtTxt = d.completedThisMonth.length ? OPS.won(d.monthAmount) : '0원';
    html += '<section class="op-sec" aria-label="이번 달 정산 요약">'
      + '<div class="op-sum-card tp-settle">'
      + '<div class="s-top"><b>이번 달 예정 정산</b><span class="op-pill is-warn">원장 연동 준비 중</span></div>'
      + '<p class="tp-amount' + (d.completedThisMonth.length ? '' : ' is-zero') + '">' + esc(amtTxt) + '</p>'
      + '<div class="op-sum-grid">'
      + '<div class="c"><span>방문 완료</span><b>' + d.completedThisMonth.length + '회</b></div>'
      + '<div class="c"><span>회당 수당</span><b>70,000원</b></div>'
      + '<div class="c"><span>확정 기준</span><b>D+3</b></div>'
      + '</div>'
      + '<p class="tp-hint">서버 정산 원장 연동 준비 중 — 확정·지급 상태는 아직 서버에 기록되지 않아요. 위 금액은 방문 완료 기준 예정 금액이에요.</p>'
      + '</div></section>';

    html += '<section class="op-sec" aria-label="정산 기준"><div class="op-policy"><h3>정산 기준</h3><dl>'
      + '<div class="prow"><dt>정산 확정</dt><dd>회차 완료 <b>D+3</b> 정산 확정<small>방문 완료 후 3일 뒤 확정돼요.</small></dd></div>'
      + '<div class="prow"><dt>지급일</dt><dd>월 2회 <b>15일 · 말일</b> 지급<small>확정된 회차가 다음 지급일에 지급돼요.</small></dd></div>'
      + '<div class="prow"><dt>회당 단가</dt><dd>고객 결제 90,000원 = 선생님 수당 <b>70,000원</b> + 수수료 20,000원<small>수수료 20,000원에는 운영·결제 5,000원이 포함돼요.</small></dd></div>'
      + '<div class="prow"><dt>배상책임보험</dt><dd>회사(똑똑쌤) 일괄 가입 예정<small>활동 시작 전 적용 · 선생님 개인 가입은 필요 없어요.</small></dd></div>'
      + '</dl></div></section>';

    html += '<section class="op-sec" aria-label="완료 내역"><div class="op-sec-label"><span>완료 내역</span><span class="cnt">' + d.completed.length + '건</span></div>';
    if (!d.completed.length) {
      html += '<div class="op-empty"><div class="e-ic">' + icon('bank', { size: 24 }) + '</div><b>아직 완료된 방문이 없어요</b><p>방문 일지를 저장하면 완료 내역에 표시돼요.</p></div>';
    } else {
      var done = d.completed.slice().sort(function (a, b) { return String(b.dateIso || '').localeCompare(String(a.dateIso || '')); });
      html += '<div class="tp-list">' + done.map(function (bk) {
        return '<button class="tp-donecard" type="button" data-tp-open="patient" data-tp-id="' + esc(OPS.tpPatientKey(bk)) + '">'
          + '<span class="tp-vtop"><b class="tp-vtime">' + esc(shortDay(bk.dateIso) + ' ' + (bk.time || '')) + '</b><span class="tp-vname">' + esc(bk.name || '이름 없음') + ' 님</span><span class="op-status is-done">방문 완료</span></span>'
          + '<span class="tp-doneamt">' + esc(OPS.won(70000)) + ' <small>예정</small></span>'
          + '<span class="tp-vsub">' + esc([bk.passName, bk.region].filter(Boolean).join(' · ')) + '</span></button>';
      }).join('') + '</div>';
    }
    html += '</section>';
    return html;
  }

  /* ---------- 5) 내 정보 ---------- */
  function tpMyHtml() {
    var t = OPS.tp;
    var p = t.profile;
    var app = p.app || null, apr = p.approved || null;
    var html = tpHead('내 정보', '승인 상태 · 자격 · 역할 전환', { refresh: true, loading: p.loading || t.bookings.loading });
    html += tpDemoNote();
    html += tpBannerHtml();
    if (t.roleChecked && !t.roleOk && t.roleError === 'teacher_required') return html + tpNotTeacherHtml();
    if (p.loading && !app) { html += tpLoadingHtml(); return html; }
    if (p.error && !app) { html += '<div class="op-banner" role="alert">' + icon('alert', { size: 18 }) + '<span>선생님 정보를 불러오지 못했어요. ' + esc(tpErrText(p.error)) + '</span><button type="button" data-tp-act="refresh">다시 시도</button></div>'; }

    var stKey = app ? String(app.status || 'received') : '';
    var stMap = { approved: { label: '승인 완료', cls: 'is-done' }, received: { label: '심사 중', cls: 'is-wait' }, contacted: { label: '심사 중', cls: 'is-wait' }, rejected: { label: '반려', cls: 'is-off' } };
    var sm = stMap[stKey] || { label: '지원 전', cls: 'is-gray' };
    var name = (app && app.name) || (apr && apr.name) || '선생님';
    var metaBits = [];
    if (app && app.license) metaBits.push(app.license);
    var ct = OPS.careerTxt(app);
    if (ct) metaBits.push('경력 ' + ct);
    if (app && app.field) metaBits.push(app.field);
    var area = app && Array.isArray(app.districts) && app.districts.length ? app.districts.join(' · ') : ((app && app.region) || '');
    var badges = '';
    if (apr) {
      var v = apr.verified || {};
      badges += '<span class="op-pill ' + (v.license ? 'is-done' : 'is-gray') + '">' + (v.license ? '면허 확인' : '면허 확인 중') + '</span>';
      badges += '<span class="op-pill ' + (v.career ? 'is-done' : 'is-gray') + '">' + (v.career ? '경력 확인' : '경력 확인 중') + '</span>';
      badges += '<span class="op-pill ' + (apr.insuranceChecked ? 'is-done' : 'is-gray') + '">' + (apr.insuranceChecked ? '보험 확인' : '보험 확인 중') + '</span>';
    } else if (app) {
      badges += '<span class="op-pill is-gray">승인 후 검증 배지 표시</span>';
    }

    html += '<section class="op-sec" aria-label="선생님 프로필"><div class="tp-profile">'
      + '<div class="tp-prof-top"><span class="tp-pav lg" aria-hidden="true">' + esc(tpInitial(name)) + '</span>'
      + '<div class="tp-prof-txt"><h2>' + esc(name) + ' <span class="op-status ' + sm.cls + '">' + esc(sm.label) + '</span></h2>'
      + '<p>' + esc(metaBits.join(' · ') || '선생님 지원서 정보 없음') + '</p></div></div>'
      + (area ? '<p class="tp-vsub">활동 지역 · ' + esc(area) + '</p>' : '')
      + (badges ? '<div class="tp-badges">' + badges + '</div>' : '')
      + (app && app.intro ? '<p class="tp-vsub tp-intro">' + esc(app.intro) + '</p>' : '')
      + '</div></section>';

    html += '<section class="op-sec" aria-label="선생님 메뉴"><div class="op-menu-card">'
      + '<a class="op-menu-row" href="index.html?v=257#/apply"><span class="mic" aria-hidden="true">' + icon('file-check', { size: 19 }) + '</span><span class="m-txt"><b>선생님 지원서</b><span>지원서 내용 보기 · 수정</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></a>'
      + '<button class="op-menu-row" type="button" data-tp-open="guide"><span class="mic" aria-hidden="true">' + icon('info', { size: 19 }) + '</span><span class="m-txt"><b>공지 · 이용안내</b><span>방문 · 정산 · 보험 · 심사 안내</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>'
      + '<button class="op-menu-row" type="button" data-tp-open="settings"><span class="mic is-gray" aria-hidden="true">' + icon('gear', { size: 19 }) + '</span><span class="m-txt"><b>설정</b><span>기기 저장 초기화 · 앱 정보</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>'
      + '</div></section>';

    html += '<section class="op-sec" aria-label="역할 전환">'
      + '<div class="op-sec-label"><span>역할 전환</span></div>'
      + '<div class="op-roleswitch" role="tablist" aria-label="역할 전환">'
      + '<a role="tab" aria-selected="false" href="index.html?v=257">' + icon('user', { size: 18 }) + '<span>환자</span></a>'
      + '<button role="tab" aria-selected="true" type="button" disabled>' + icon('file-check', { size: 18 }) + '<span>선생님</span></button>'
      + '<a role="tab" aria-selected="false" href="#screen=admin">' + icon('shield', { size: 18 }) + '<span>운영</span></a>'
      + '</div></section>';

    html += '<section class="op-sec" aria-label="로그아웃"><div class="op-menu-card">'
      + '<button class="op-menu-row is-danger" type="button" data-tp-act="logout"><span class="mic is-gray" aria-hidden="true">' + icon('logout', { size: 19 }) + '</span><span class="m-txt"><b>로그아웃</b><span>환자 앱과 같은 로그인 세션을 함께 지워요</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>'
      + '</div></section>';

    html += '<footer class="op-foot"><p class="ver">똑똑쌤 선생님 ' + esc(OPS.version) + '</p>'
      + '<p class="note">똑똑쌤은 의료기관이 아니에요. 방문 재활 운동·일상 기능 관리를 돕는 비의료 서비스예요.</p></footer>';
    return html;
  }

  function tpNotTeacherHtml() {
    return '<section class="op-sec" aria-label="선생님 계정 안내"><div class="op-empty tp-notteacher">'
      + '<div class="e-ic">' + icon('user', { size: 24 }) + '</div>'
      + '<b>이 번호는 선생님으로 등록되어 있지 않아요</b>'
      + '<p>선생님 지원서를 먼저 접수하면 운영팀이 면허·경력을 심사한 뒤 승인해 드려요.</p>'
      + '<a class="btn" href="index.html?v=257#/apply">선생님 지원서 쓰기</a>'
      + '<a class="btn line" href="index.html?v=257">환자 앱으로 가기</a>'
      + '<button class="btn soft" type="button" data-tp-act="logout">다른 번호로 로그인</button>'
      + '</div></section>';
  }
  OPS.tpNotTeacherHtml = tpNotTeacherHtml;

  /* ---------- 렌더 ---------- */
  OPS.tpRender = function () {
    var app = D.getElementById('opsApp');
    var screen = D.getElementById('opsScreen');
    var tabbar = D.getElementById('opsTabbar');
    if (!app || !screen || !tabbar) return;
    var t = OPS.tp;
    if (!OPS.isDemo() && !OPS.authSession()) {
      app.setAttribute('data-screen', 'tp-gate');
      app.classList.add('no-tabbar');
      tabbar.classList.remove('on'); tabbar.innerHTML = '';
      screen.setAttribute('data-tab', 'tp-gate');
      screen.innerHTML = tpGateHtml();
      tpGateBind();
      return;
    }
    if (t.roleChecked && !t.roleOk && t.roleError === 'teacher_required') {
      /* 선생님 계정이 아니면 탭바 없이 안내 화면 */
      app.classList.add('no-tabbar');
      tabbar.classList.remove('on'); tabbar.innerHTML = '';
      app.setAttribute('data-screen', 'tp-notteacher');
      screen.setAttribute('data-tab', 'tp-notteacher');
      screen.innerHTML = tpNotTeacherHtml();
      return;
    }
    if (TP_TABS.indexOf(t.tab) === -1) t.tab = 'today';
    app.classList.remove('no-tabbar');
    app.setAttribute('data-screen', 'tp-' + t.tab);
    tabbar.innerHTML = tpTabbarHtml(t.tab);
    tabbar.classList.add('on');
    screen.setAttribute('data-tab', 'tp-' + t.tab);
    var html = '';
    if (t.tab === 'schedule') html = tpScheduleHtml();
    else if (t.tab === 'patients') html = tpPatientsHtml();
    else if (t.tab === 'settle') html = tpSettleHtml();
    else if (t.tab === 'my') html = tpMyHtml();
    else html = tpTodayHtml();
    screen.innerHTML = html;
  };
  OPS.teacherHtml = function () { return tpTodayHtml(); };

  function scrollTop() { try { var s = D.getElementById('opsScroll'); if (s) s.scrollTop = 0; } catch (e) {} }
  OPS.tpSetTab = function (tab) {
    var t = OPS.tp;
    if (TP_TABS.indexOf(tab) === -1) return;
    t.tab = tab;
    try { OPS.writeHashFor && OPS.writeHashFor(); } catch (e) {}
    OPS.tpRender();
    scrollTop();
    if (tab === 'my' && !t.profile.loaded) OPS.tpLoadProfile(false);
    if (tab === 'today' && t.bookings.loaded) { try { OPS.tpAfterBookings(); } catch (e2) {} }
  };

  /* ---------- 동작 ---------- */
  OPS.tpAccept = function (id) {
    var bk = OPS.tpFindBooking(id); if (!bk) return;
    var loc = OPS.tpLocal();
    loc.decisions[id] = 'accepted';
    saveLocal();
    OPS.toast('수락했어요 · 이 기기에 저장돼요');
    OPS.tpRender();
    if (OPS.state.sheet.open) { try { OPS.renderSheet(); } catch (e) {} }
  };
  OPS.tpReject = function (id) {
    var bk = OPS.tpFindBooking(id); if (!bk) return;
    var loc = OPS.tpLocal();
    loc.decisions[id] = 'rejected';
    saveLocal();
    OPS.toast('거절했어요 · 이 기기에 저장돼요');
    OPS.tpRender();
    if (OPS.state.sheet.open) { try { OPS.renderSheet(); } catch (e) {} }
  };
  OPS.tpVisitStart = function (id) {
    var bk = OPS.tpFindBooking(id); if (!bk) return;
    var loc = OPS.tpLocal();
    loc.visits[id] = 'started';
    saveLocal();
    OPS.toast('방문을 시작했어요 · 2분 일지를 남겨 보세요');
    OPS.tpRender();
    if (OPS.state.sheet.open) { try { OPS.renderSheet(); } catch (e) {} }
  };
  OPS.tpToggleDay = function (date, kind) {
    if (!date) return;
    var loc = OPS.tpLocal();
    var cur = loc.dayStatus[date] || '';
    var next = cur === kind ? '' : kind;
    if (next) loc.dayStatus[date] = next; else delete loc.dayStatus[date];
    saveLocal();
    OPS.toast(next === 'closed' ? '이 날을 마감했어요 · 이 기기에 저장돼요' : (next === 'exception' ? '예외일로 지정했어요 · 이 기기에 저장돼요' : '마감을 풀었어요'));
    OPS.tpRender();
  };
  OPS.tpMonthShift = function (delta) {
    var t = OPS.tp;
    if (!t.month) t.month = monthOf(OPS.todayKey());
    var y = Number(t.month.slice(0, 4)), m = Number(t.month.slice(5, 7));
    var d = new Date(y, m - 1 + (delta || 0), 1);
    t.month = d.getFullYear() + '-' + pad2(d.getMonth() + 1);
    OPS.tpRender();
  };
  OPS.tpSelectDay = function (key) {
    var t = OPS.tp;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(key || ''))) return;
    t.selDay = key;
    t.month = monthOf(key);
    OPS.tpRender();
  };
  OPS.tpCalToday = function () {
    var t = OPS.tp;
    t.month = monthOf(OPS.todayKey()); t.selDay = OPS.todayKey();
    OPS.tpRender();
  };

  OPS.tpLogout = function () {
    try { OPS.closeSheet(); } catch (e) {}
    OPS.logout();
    OPS.tpGateReset('로그아웃했어요.');
    OPS.tp.roleOk = false; OPS.tp.roleChecked = false; OPS.tp.roleError = '';
    OPS.tp.bookings.loaded = false; OPS.tp.bookings.items = []; OPS.tp.bookings.error = '';
    OPS.tp.profile.loaded = false; OPS.tp.profile.app = null; OPS.tp.profile.approved = null; OPS.tp.profile.error = '';
    OPS.tp.records = {}; OPS.tp.chats = {};
    OPS.tpRender(); scrollTop();
  };

  /* 시트 열기 — 타입별 선행 불러오기 */
  OPS.tpOpen = function (type, id) {
    var sheetType = 'tp-' + type;
    if (type === 'notify') {
      OPS.openSheet('tp-notify', '');
      return;
    }
    if (type === 'report') {
      OPS.openSheet('tp-report', id || '');
      if (id) OPS.tpLoadPatientRecords(id, false).then(function () { if (OPS.state.sheet.open && OPS.state.sheet.type === 'tp-report') OPS.renderSheet(); });
      return;
    }
    if (type === 'patient') {
      OPS.openSheet(sheetType, id || '');
      return;
    }
    if (type === 'journal-view' || type === 'journal' || type === 'eval' || type === 'chat' || type === 'fixed') {
      OPS.openSheet(sheetType, id || '');
      if (type === 'journal-view') OPS.tpLoadRecords(id, true).then(function () { OPS.renderSheet(); });
      if (type === 'journal') { OPS.tpLoadRecords(id, false).then(function () {}); }
      if (type === 'chat') OPS.tpLoadChat(id, true).then(function () { OPS.renderSheet(); });
      return;
    }
    OPS.openSheet(sheetType, id || '');
  };

  /* 탭바 [data-tp-tab] · [data-tp-*] 클릭 위임 */
  OPS.tpClick = function (e, t) {
    if (!t || !t.closest) return false;
    var tt = t.closest('[data-tp-tab]');
    if (tt) { e.preventDefault(); OPS.tpSetTab(tt.getAttribute('data-tp-tab')); return true; }
    var tm = t.closest('[data-tp-month]');
    if (tm) { e.preventDefault(); OPS.tpMonthShift(Number(tm.getAttribute('data-tp-month')) || 0); return true; }
    var td = t.closest('[data-tp-day]');
    if (td) { e.preventDefault(); OPS.tpSelectDay(td.getAttribute('data-tp-day')); return true; }
    var to = t.closest('[data-tp-open]');
    if (to) { e.preventDefault(); OPS.tpOpen(to.getAttribute('data-tp-open'), to.getAttribute('data-tp-id') || ''); return true; }
    var ta = t.closest('[data-tp-act]');
    if (ta) {
      var act = ta.getAttribute('data-tp-act');
      if (act === 'cal-today') { e.preventDefault(); OPS.tpCalToday(); return true; }
      if (act === 'refresh') {
        e.preventDefault(); OPS.toast('새로고침하고 있어요');
        OPS.tp.bookings.loaded = false; OPS.tp.profile.loaded = false;
        OPS.tpLoad(true); return true;
      }
      if (act === 'accept') { e.preventDefault(); OPS.tpAccept(ta.getAttribute('data-id')); return true; }
      if (act === 'reject') { e.preventDefault(); OPS.tpReject(ta.getAttribute('data-id')); return true; }
      if (act === 'visit-start') { e.preventDefault(); OPS.tpVisitStart(ta.getAttribute('data-id')); return true; }
      if (act === 'day-closed') { e.preventDefault(); OPS.tpToggleDay(ta.getAttribute('data-date'), 'closed'); return true; }
      if (act === 'day-exception') { e.preventDefault(); OPS.tpToggleDay(ta.getAttribute('data-date'), 'exception'); return true; }
      if (act === 'regular-open') { e.preventDefault(); OPS.tpOpen('regular', ''); return true; }
      if (act === 'notify-open') {
        e.preventDefault();
        var nid = ta.getAttribute('data-nid') || '';
        var ntype = ta.getAttribute('data-ntype') || 'patient';
        var noid = ta.getAttribute('data-noid') || '';
        if (nid) OPS.tpMarkNotify(nid);
        OPS.tpRender();
        OPS.tpOpen(ntype === 'journal-view' ? 'journal-view' : 'patient', noid);
        return true;
      }
      if (act === 'notify-read-all') { e.preventDefault(); OPS.tpReadAllNotify(); return true; }
      if (act === 'logout') { e.preventDefault(); OPS.tpLogout(); return true; }
      if (OPS.tpSheetAct && OPS.tpSheetAct(e, ta, act) === true) return true;
    }
    return false;
  };

  OPS.tpAfterRender = function () {};
})();

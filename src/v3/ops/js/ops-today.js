/* ==========================================================================
   똑똑쌤 v252 — 운영 콘솔 '오늘' 탭
   · 1줄 KPI(예약·문의 / 결제 / 심사 대기 / 상담) — 실서버 데이터 기준, 없으면 0 · 미연결
   · 우선 처리 카드 3장(오늘 방문 · 처리 대기 · 오늘 결제) → 탭 시 상세 시트
   · 최근 접수 3건
   ========================================================================== */
(function () {
  'use strict';
  var OPS = window.OPS;
  if (!OPS) return;
  var esc = OPS.esc, icon = OPS.icon;

  OPS.derived = function () {
    var st = OPS.state;
    var items = st.intake.items || [];
    var orders = st.orders.items || [];
    var today = OPS.todayKey();
    var bookings = [], teachers = [];
    items.forEach(function (it) { if (!it) return; if (it.kind === 'teacher') teachers.push(it); else bookings.push(it); });
    var consults = bookings.filter(function (it) { return OPS.isConsult(it); });
    var plainBookings = bookings.filter(function (it) { return !OPS.isConsult(it); });
    var todayBookings = bookings.filter(function (it) { return OPS.localKeyOf(it.receivedAt) === today; });
    var todayOrdersDone = orders.filter(function (o) { return o && o.status === 'done' && OPS.localKeyOf(o.approvedAt || o.createdAt) === today; });
    var todayOrdersSum = todayOrdersDone.reduce(function (n, o) { return n + (Number(o.amount) || 0); }, 0);
    var visitsToday = bookings.filter(function (it) { return String(it.dateIso || '') === today && ['assigned', 'confirmed', 'completed'].indexOf(String(it.status)) >= 0; });
    var upcoming = bookings.filter(function (it) { return it.dateIso && String(it.dateIso) >= today && (it.status === 'assigned' || it.status === 'confirmed'); })
      .sort(function (a, b) { return (String(a.dateIso) + String(a.time || '')).localeCompare(String(b.dateIso) + String(b.time || '')); });
    var pendingAssign = plainBookings.filter(function (it) { return OPS.isWaitStatus(it.status); });
    var pendingTeachers = teachers.filter(function (it) { return OPS.isWaitStatus(it.status); });
    var pendingConsults = consults.filter(function (it) { return it.status === 'received'; });
    var pendingOrders = orders.filter(function (o) { return o && (o.status === 'pending' || o.status === 'confirming'); });
    var todayCancels = bookings.filter(function (it) { return it.status === 'canceled' && OPS.localKeyOf(it.updatedAt || it.receivedAt) === today; });
    var reviewsPending = (st.reviews.items || []).filter(function (r) { return r && (r.status || 'pending') === 'pending'; });
    var pendingTotal = pendingAssign.length + pendingTeachers.length + pendingConsults.length + pendingOrders.length + todayCancels.length;
    var doneOrders = orders.filter(function (o) { return o && o.status === 'done'; });
    var doneOrdersSum = doneOrders.reduce(function (n, o) { return n + (Number(o.amount) || 0); }, 0);
    var canceledOrders = orders.filter(function (o) { return o && (o.status === 'canceled' || o.status === 'partial_canceled'); });
    return {
      today: today, bookings: bookings, teachers: teachers, consults: consults, plainBookings: plainBookings,
      todayBookings: todayBookings, todayOrdersDone: todayOrdersDone, todayOrdersSum: todayOrdersSum,
      visitsToday: visitsToday, upcoming: upcoming, pendingAssign: pendingAssign, pendingTeachers: pendingTeachers,
      pendingConsults: pendingConsults, pendingOrders: pendingOrders, todayCancels: todayCancels,
      reviewsPending: reviewsPending, pendingTotal: pendingTotal,
      doneOrders: doneOrders, doneOrdersSum: doneOrdersSum, canceledOrders: canceledOrders
    };
  };

  function fmtDay(dateIso) {
    var s = String(dateIso || '');
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
    if (!m) return s;
    if (s === OPS.todayKey()) return '오늘';
    return Number(m[2]) + '.' + Number(m[3]);
  }
  OPS.fmtDay = fmtDay;

  function headHtml(title, sub, opts) {
    opts = opts || {};
    var actions = '';
    if (opts.refresh) {
      actions = '<button class="iconbtn" type="button" data-act="refresh" aria-label="새로고침"' + (opts.loading ? ' aria-busy="true"' : '') + '>' + icon('refresh', { size: 22 }) + '</button>';
    }
    return '<header class="op-head"><div class="op-head-txt">'
      + '<p class="op-eyebrow">' + esc(opts.eyebrow || '똑똑쌤 운영 콘솔') + '</p>'
      + '<h1>' + esc(title) + '</h1>'
      + (sub ? '<p class="op-sub">' + esc(sub) + '</p>' : '')
      + '</div><div class="op-head-actions">' + actions + '</div></header>';
  }
  OPS.headHtml = headHtml;

  OPS.bannerHtml = function () {
    var st = OPS.state;
    if (!st.sessionExpired) return '';
    return '<div class="op-banner" role="alert">' + icon('lock', { size: 18 })
      + '<span>관리자 인증이 만료됐어요. 다시 로그인해 주세요.</span>'
      + '<button type="button" data-act="relogin">다시 로그인</button></div>';
  };

  OPS.demoNoteHtml = function () {
    if (!OPS.isDemo()) return '';
    return '<div class="op-demo-note" role="note"><b>시연용 예시</b><span>실제 서버·결제·문자에 연결되지 않아요.</span></div>';
  };

  OPS.intakeLoadingHtml = function () {
    return '<div class="op-loading" role="status" aria-live="polite"><i></i><i></i><i></i><p>서버에서 불러오는 중이에요</p></div>';
  };

  OPS.intakeErrorHtml = function (code) {
    return '<div class="op-error" role="alert">'
      + '<div class="e-ic">' + icon('alert', { size: 22 }) + '</div>'
      + '<b>불러오지 못했어요</b>'
      + '<p>' + esc(OPS.errText(code || 'network')) + '</p>'
      + '<button class="btn" type="button" data-act="refresh">다시 시도</button></div>';
  };

  OPS.todayHtml = function () {
    var st = OPS.state, d = OPS.derived();
    var loadingIntake = st.intake.loading && !st.intake.items.length;
    var errIntake = st.intake.error && !st.intake.items.length ? st.intake.error : '';
    var errOrders = st.orders.error && !st.orders.items.length ? st.orders.error : '';
    var connected = !errIntake && !errOrders && !loadingIntake;
    var html = headHtml('오늘', OPS.todayLabel(), { refresh: true, loading: st.intake.loading || st.orders.loading });
    html += OPS.demoNoteHtml();
    html += OPS.bannerHtml();

    if (loadingIntake && !st.orders.items.length) {
      html += OPS.intakeLoadingHtml();
      return html;
    }
    if (errIntake && errOrders) {
      html += OPS.intakeErrorHtml(errIntake);
      return html;
    }

    /* ---- 1줄 KPI ---- */
    var statusPill = '';
    if (OPS.isDemo()) statusPill = '<span class="op-pill is-blue">시연 예시</span>';
    else if (errIntake || errOrders) statusPill = '<span class="op-pill is-warn">일부 미연결</span>';
    else if (st.intake.loading || st.orders.loading) statusPill = '<span class="op-pill is-gray">불러오는 중</span>';
    else statusPill = '<span class="op-pill is-blue">실서버 기준</span>';
    var kpiVal = function (n, warn, off) {
      if (!connected && off) return '<span class="k-val is-off">—</span>';
      return '<span class="k-val' + (off ? ' is-zero' : (warn ? ' is-warn' : '')) + '">' + esc(String(n)) + '</span>';
    };
    html += '<section class="op-sec" aria-label="오늘 요약">'
      + '<div class="op-kpi-card">'
      + '<div class="op-kpi-head"><b>오늘 요약</b>' + statusPill + '</div>'
      + '<div class="op-kpi">'
      + '<div class="cell">' + kpiVal(d.todayBookings.length, d.todayBookings.length > 0, !connected) + '<span class="k-label">예약·문의</span></div>'
      + '<div class="cell">' + kpiVal(d.todayOrdersDone.length, false, !connected) + '<span class="k-label">결제</span></div>'
      + '<div class="cell">' + kpiVal(d.pendingTeachers.length, d.pendingTeachers.length > 0, !connected) + '<span class="k-label">심사 대기</span></div>'
      + '<div class="cell">' + kpiVal(d.pendingConsults.length, d.pendingConsults.length > 0, !connected) + '<span class="k-label">상담</span></div>'
      + '</div></div></section>';

    if (errIntake) html += '<div class="op-banner" role="alert">' + icon('alert', { size: 18 }) + '<span>예약·문의 목록을 불러오지 못했어요.</span><button type="button" data-act="refresh">다시 시도</button></div>';
    if (errOrders) html += '<div class="op-banner" role="alert">' + icon('alert', { size: 18 }) + '<span>결제 내역을 불러오지 못했어요.</span><button type="button" data-act="refresh">다시 시도</button></div>';

    /* ---- 우선 처리 카드 3장 ---- */
    var nv = d.upcoming[0] || null;
    var visitSub;
    if (d.visitsToday.length) {
      visitSub = (nv && String(nv.dateIso) === d.today)
        ? ('확정된 오늘 방문 · 다음 ' + (nv.time || '') + ' ' + (nv.name || '') + ' 방문')
        : '확정·배정된 오늘 방문 일정';
    } else {
      visitSub = nv ? ('오늘은 없어요 · 다음 방문 ' + fmtDay(nv.dateIso) + ' ' + (nv.time || '')) : '오늘 예정된 방문이 없어요';
    }
    if (!connected) visitSub = '서버에 연결하면 표시돼요';
    var pendBits = [];
    if (d.pendingAssign.length) pendBits.push('배정 ' + d.pendingAssign.length);
    if (d.pendingTeachers.length) pendBits.push('심사 ' + d.pendingTeachers.length);
    if (d.pendingConsults.length) pendBits.push('상담 ' + d.pendingConsults.length);
    if (d.pendingOrders.length) pendBits.push('결제 ' + d.pendingOrders.length);
    if (d.todayCancels.length) pendBits.push('취소 ' + d.todayCancels.length);
    var pendSub = d.pendingTotal ? pendBits.join(' · ') : '지금 처리할 건이 없어요';
    if (!connected) pendSub = '서버에 연결하면 표시돼요';
    var paySub = d.todayOrdersDone.length
      ? (d.todayOrdersDone.length + '건 승인 · ' + OPS.won(d.todayOrdersSum))
      : '오늘 완료된 결제가 없어요';
    if (!connected) paySub = '서버에 연결하면 표시돼요';

    html += '<section class="op-sec" aria-label="우선 처리">'
      + '<div class="op-cards">'
      + card('today-visits', 'calendar', '오늘 방문', visitSub, connected ? d.visitsToday.length : null, '건', d.visitsToday.length > 0, !connected)
      + card('today-pending', 'alert', '처리 대기', pendSub, connected ? d.pendingTotal : null, '건', d.pendingTotal > 0, !connected)
      + card('today-pay', 'card', '오늘 결제', paySub, connected ? d.todayOrdersDone.length : null, '건', false, !connected)
      + '</div></section>';

    /* ---- 최근 접수 ---- */
    var recent = (st.intake.items || []).slice(0, 3);
    if (recent.length) {
      html += '<section class="op-sec" aria-label="최근 접수">'
        + '<div class="op-sec-label"><span>최근 접수</span><span class="cnt">최신 ' + recent.length + '건</span></div>'
        + '<div class="op-list">' + recent.map(function (it) { return OPS.intakeRowHtml(it); }).join('') + '</div>'
        + '</section>';
    } else if (connected) {
      html += '<section class="op-sec" aria-label="최근 접수">'
        + '<div class="op-empty"><div class="e-ic">' + icon('doc', { size: 24 }) + '</div>'
        + '<b>아직 접수된 예약·문의가 없어요</b>'
        + '<p>고객이 앱에서 예약·문의를 남기면 여기에 바로 표시돼요.</p></div></section>';
    }
    return html;
  };

  function card(act, ic, title, sub, n, unit, warn, off) {
    var icoCls = off ? ' is-gray' : (warn ? ' is-warn' : '');
    var num = (n == null) ? '<span class="n is-zero"><b>—</b></span>'
      : '<span class="n' + (n > 0 ? '' : ' is-zero') + '"><b>' + esc(String(n)) + '</b><i>' + esc(unit) + '</i></span>';
    return '<button class="op-card" type="button" data-act="' + act + '" aria-label="' + esc(title + ' ' + sub) + '">'
      + '<span class="ico' + icoCls + '" aria-hidden="true">' + icon(ic, { size: 22 }) + '</span>'
      + '<span class="txt"><span class="t">' + esc(title) + '</span><span class="s">' + esc(sub) + '</span></span>'
      + num + '<span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>';
  }

  /* ---------- 오늘 방문 시트 ---------- */
  OPS.visitsSheetModel = function () {
    var d = OPS.derived();
    return { title: '오늘 방문', items: d.visitsToday, empty: '오늘 예정된 방문이 없어요', emptySub: '배정 탭의 확정 예약에 방문 날짜가 잡히면 여기에 표시돼요.' };
  };

  /* ---------- 처리 대기 시트 ---------- */
  OPS.pendingSheetModel = function () {
    var d = OPS.derived();
    var rows = [
      { label: '배정 대기', n: d.pendingAssign.length, sub: '접수된 예약에 선생님·일정을 정해요', tab: 'assign', seg: 'wait' },
      { label: '선생님 심사 대기', n: d.pendingTeachers.length, sub: '서류·면허 확인 후 승인·반려', tab: 'assign', seg: 'wait' },
      { label: '상담 대기', n: d.pendingConsults.length, sub: '아직 답하지 않은 상담·문의', tab: 'consult', seg: '' },
      { label: '결제 대기', n: d.pendingOrders.length, sub: '승인 전·확인 중인 주문', tab: 'pay', seg: 'all' },
      { label: '오늘 취소', n: d.todayCancels.length, sub: '취소된 예약 — 환불·일정을 확인해요', tab: 'assign', seg: 'all' }
    ];
    return { title: '처리 대기', rows: rows, total: d.pendingTotal };
  };
})();

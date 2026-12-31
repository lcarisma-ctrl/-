/* 똑똑쌤 v237 — 운영 콘솔 정산 탭: 카드 결제 내역(토스) · 전액 취소·환불
   · GET  /api/pay/orders?limit=100  (X-Admin-Token) → 최신순 주문 목록
   · POST /api/pay/cancel            (X-Admin-Token) → {orderId, cancelReason} 전액 취소
   · demo.html(__TT_DEMO156__) 에서는 /api/pay/* 를 한 번도 호출하지 않고 예시 2건(완료 1·취소 1)만 보여 준다.
   · 실패하면 사유를 보여 주고 목록·주문 상태를 바꾸지 않는다. */
(function () {
  'use strict';
  var D = document, W = window;
  var API = 'https://49-247-132-133.sslip.io';
  var ADMIN_KEY = 'ttokttok_admin_session_v1';
  var LIMIT = 100;

  function $(id) { return D.getElementById(String(id).replace('#', '')); }
  function isDemo() { return !!W.__TT_DEMO156__; }
  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function won(n) {
    var v = Math.round(Number(n) || 0);
    try { return v.toLocaleString('ko-KR') + '원'; } catch (e) { return String(v).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원'; }
  }
  function fmtAt(iso) {
    var s = String(iso || '').trim();
    if (!s) return '';
    var m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(s);
    if (m) return m[1] + '.' + m[2] + '.' + m[3] + ' ' + m[4] + ':' + m[5];
    return s.replace('T', ' ').slice(0, 16);
  }
  function safeUrl(u) {
    var s = String(u || '').trim();
    return /^https:\/\/[^\s"'<>]+$/i.test(s) ? s : '';
  }
  function adminToken() {
    try {
      if (W.__ttokttokAdmin80 && W.__ttokttokAdmin80.stored) {
        var st = W.__ttokttokAdmin80.stored();
        if (st && st.token) return String(st.token);
      }
    } catch (e0) {}
    try {
      var a = JSON.parse(W.localStorage.getItem(ADMIN_KEY) || 'null');
      if (a && a.token && (!Number(a.trust_until || 0) || Number(a.trust_until) > Math.floor(Date.now() / 1000))) return String(a.token);
    } catch (e1) {}
    return '';
  }
  function toastMsg(msg) {
    try { if (typeof W.__ttToast98 === 'function') { W.__ttToast98(msg); return; } } catch (e0) {}
    try { if (typeof W.toast === 'function') { W.toast(msg); return; } } catch (e1) {}
    try {
      var el = $('toast');
      if (el) {
        el.textContent = String(msg);
        el.classList.add('is-on');
        clearTimeout(toastMsg._t);
        toastMsg._t = setTimeout(function () { el.classList.remove('is-on'); }, 2600);
      }
    } catch (e2) {}
  }

  var ST_LABEL = { done: '결제완료', canceled: '취소됨', partial_canceled: '부분취소', pending: '대기', confirming: '확인 중' };
  function statusLabel(st) { return ST_LABEL[String(st || '')] || (st ? String(st) : '대기'); }
  function statusClass(st) {
    st = String(st || '');
    if (st === 'done') return 'is-done';
    if (st === 'canceled') return 'is-canceled';
    if (st === 'partial_canceled') return 'is-partial';
    return 'is-pending';
  }
  function filterMatch(it, f) {
    var st = String((it && it.status) || '');
    if (!f || f === 'all') return true;
    if (f === 'done') return st === 'done';
    if (f === 'canceled') return st === 'canceled' || st === 'partial_canceled';
    if (f === 'pending') return st === 'pending' || st === 'confirming';
    return true;
  }

  function demoRows() {
    return [
      {
        orderId: 'TT-261230-DEMO', status: 'done', tossStatus: 'DONE', passId: 'p1', passName: '1회권', kind: 'pass',
        amount: 90000, balanceAmount: 90000, method: '카드', easyPay: '',
        approvedAt: '2026-12-30T10:15:00+09:00', createdAt: '2026-12-30T10:14:40+09:00',
        receiptUrl: 'https://example.com/toss-receipt-demo', customerName: '김○', phoneMasked: '010-****-1234',
        bookingId: 'BK261230101500', cancels: [], lastError: ''
      },
      {
        orderId: 'TT-261229-DEMO', status: 'canceled', tossStatus: 'CANCELED', passId: 'p10', passName: '10회권', kind: 'pass',
        amount: 900000, balanceAmount: 0, method: '간편결제', easyPay: '토스페이',
        approvedAt: '2026-12-29T16:40:00+09:00', createdAt: '2026-12-29T16:39:30+09:00',
        receiptUrl: '', customerName: '박○', phoneMasked: '010-****-5678',
        bookingId: '', lastError: '',
        cancels: [{ cancelAmount: 900000, cancelReason: '고객 환불 요청', canceledAt: '2026-12-29T17:05:00+09:00', cancelStatus: 'DONE', by: 'admin' }]
      }
    ];
  }

  var state = {
    source: 'live', items: [], total: null, loaded: false, loading: false,
    filter: 'all', error: '', at: 0, busy: false, promise: null
  };
  var modal = { open: false, orderId: '', prevFocus: null };
  var lastVisible = false;
  var checkQueued = false;

  /* ---------- 그리기 ---------- */
  function cardHtml(it) {
    var st = String(it.status || '');
    var methodTxt = [it.method, it.easyPay].filter(function (x) { return !!x; }).join(' · ');
    var whoTxt = [it.customerName, it.phoneMasked].filter(function (x) { return !!x; }).join(' ') || '';
    /* v238 — 내부 코드(passId)는 화면에 노출하지 않고 data 속성으로만 둔다 */
    var passName = it.passName || '—';
    var atTxt = it.approvedAt ? fmtAt(it.approvedAt) : ((st === 'pending' || st === 'confirming') ? '미승인 · 결제 대기' : '');
    var rUrl = safeUrl(it.receiptUrl);
    var cancels = Array.isArray(it.cancels) ? it.cancels : [];
    var meta1 = [atTxt, methodTxt, whoTxt].filter(function (x) { return !!x; }).join(' · ');
    var html = '<article class="po237-card' + (st === 'canceled' ? ' is-canceled' : '') + '" data-po237-order="' + esc(it.orderId) + '" data-po237-status="' + esc(st) + '" aria-label="주문 ' + esc(it.orderId) + ' ' + esc(statusLabel(st)) + ' ' + esc(won(it.amount)) + '">';
    /* 초컴팩트 3단: ① 금액+이용권 / 상태 배지 ② 메타 2줄 ③ 액션 행 */
    html += '<div class="po237-top">'
      + '<div class="po237-main"><b class="po237-amt">' + esc(won(it.amount)) + '</b><span class="po237-pass" data-pass-id="' + esc(it.passId || '') + '">' + esc(passName) + '</span></div>'
      + '<span class="po237-badge ' + statusClass(st) + '">' + esc(statusLabel(st)) + '</span></div>';
    html += '<p class="po237-m1">' + esc(meta1) + '</p>';
    html += '<p class="po237-m2"><span class="po237-oid">' + esc(it.orderId) + '</span>'
      + (it.bookingId ? ' · <span class="po237-bid">예약 ' + esc(it.bookingId) + '</span>' : '') + '</p>';
    if (cancels.length) {
      html += '<div class="po237-cancels">';
      cancels.forEach(function (c) {
        html += '<div class="po237-cl"><b>취소</b> ' + esc(fmtAt(c.canceledAt) || '—') + ' · -' + esc(won(c.cancelAmount)) + ' · ' + esc(c.cancelReason || '—') + '</div>';
      });
      html += '</div>';
    }
    html += '<div class="po237-acts">';
    if (rUrl) {
      html += '<a class="po237-receipt" href="' + esc(rUrl) + '" target="_blank" rel="noopener noreferrer" aria-label="주문 ' + esc(it.orderId) + ' 영수증 보기 (새 창)">'
        + '<svg class="ic" aria-hidden="true"><use href="#i-receipt"></use></svg>영수증 보기</a>';
    } else {
      html += '<span class="po237-receipt is-off" aria-hidden="true">영수증 없음</span>';
    }
    if (st === 'done') {
      html += '<button class="po237-cancel" type="button" data-po237-cancel="' + esc(it.orderId) + '" aria-label="주문 ' + esc(it.orderId) + ' ' + esc(won(it.amount)) + ' 전액 취소·환불">전액 취소·환불</button>';
    }
    html += '</div></article>';
    return html;
  }

  function errText(code, extra) {
    switch (String(code || '')) {
      case 'admin_required': return '관리자 인증이 필요해요(만료됐을 수 있어요). 다시 로그인한 뒤 시도해 주세요.';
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
      case 'toss_error':
        return '토스페이먼츠 오류' + (extra && extra.code ? ' (' + extra.code + ')' : '') + (extra && extra.message ? ' · ' + extra.message : '') + '. 상태를 확인한 뒤 다시 시도해 주세요.';
      case 'network': return '서버에 닿지 못했어요. 네트워크를 확인한 뒤 다시 시도해 주세요.';
      default: {
        var c = String(code || '');
        if (/^http_\d+$/.test(c)) c = '';
        return '처리하지 못했어요' + (c ? ' (' + c + ')' : '') + '. 잠시 뒤 다시 시도해 주세요.';
      }
    }
  }

  function render() {
    var list = $('po237List'); if (!list) return;
    var demo = state.source === 'demo';
    var badge = $('po237DemoBadge'); if (badge) badge.hidden = !demo;
    var btn = $('po237Refresh');
    if (btn) { btn.classList.toggle('is-loading', !!state.loading); btn.setAttribute('aria-busy', state.loading ? 'true' : 'false'); btn.disabled = false; }
    list.setAttribute('aria-busy', state.loading ? 'true' : 'false');
    /* 필터 칩 상태 */
    var chips = D.querySelectorAll('#po237Filters [data-po237-filter]');
    for (var i = 0; i < chips.length; i++) {
      var on = chips[i].getAttribute('data-po237-filter') === state.filter;
      chips[i].classList.toggle('is-on', on);
      chips[i].setAttribute('aria-selected', on ? 'true' : 'false');
    }
    /* v238 — 상태별 개수 + 1줄 요약 KPI */
    var allItems = state.items || [];
    var cnt = { all: allItems.length, done: 0, canceled: 0, pending: 0 };
    var sum = { done: 0, canceled: 0, pending: 0 };
    allItems.forEach(function (it) {
      var s2 = String((it && it.status) || '');
      if (s2 === 'done') { cnt.done++; sum.done += Number(it.amount) || 0; }
      else if (s2 === 'canceled' || s2 === 'partial_canceled') { cnt.canceled++; sum.canceled += Number(it.amount) || 0; }
      else if (s2 === 'pending' || s2 === 'confirming') { cnt.pending++; sum.pending += Number(it.amount) || 0; }
    });
    var cnEls = D.querySelectorAll('#po237Filters [data-po237-count]');
    for (var ci = 0; ci < cnEls.length; ci++) {
      var ck = cnEls[ci].getAttribute('data-po237-count');
      cnEls[ci].textContent = String(cnt[ck] || 0);
    }
    var kpi = $('po237Kpi');
    if (kpi) {
      if (!allItems.length) { kpi.innerHTML = ''; }
      else {
        var kp = ['<span class="k"><b>완료 ' + cnt.done + '건</b>' + (cnt.done ? ' · ' + esc(won(sum.done)) : '') + '</span>'];
        if (cnt.pending) kp.push('<span class="k"><b>대기 ' + cnt.pending + '건</b></span>');
        kp.push('<span class="k"><b>취소 ' + cnt.canceled + '건</b></span>');
        kpi.innerHTML = kp.join('<span class="sep" aria-hidden="true"></span>');
      }
    }
    var items = allItems.filter(function (it) { return filterMatch(it, state.filter); });
    var html = '';
    /* 새로고침 실패(기존 목록 유지) 안내 */
    if (state.error && (state.items || []).length) {
      html += '<p class="po237-err" role="alert">새로고침하지 못했어요. ' + esc(errText(state.error)) + '</p>';
    }
    if (state.loading && !(state.items || []).length) {
      html += '<p class="po237-state" role="status"><b>카드 결제 내역을 불러오는 중이에요</b>토스페이먼츠 결제 주문을 잠시만 기다려 주세요.</p>';
    } else if (state.error && !(state.items || []).length) {
      html += '<p class="po237-state is-err" role="alert"><b>카드 결제 내역을 불러오지 못했어요</b>' + esc(errText(state.error)) + '</p>';
    } else if (!state.loaded && !(state.items || []).length) {
      html += '<p class="po237-state"><b>카드 결제 내역을 불러올 준비가 됐어요</b>' + (demo ? '시연용 예시 2건을 보여 드려요.' : '새로고침을 누르면 토스 결제 주문을 불러와요.') + '</p>';
    } else if (!items.length) {
      html += '<p class="po237-state"><b>조건에 맞는 결제 내역이 없어요</b>' + (state.filter === 'all' ? '아직 토스 카드 결제 주문이 없어요. 고객이 결제하면 여기에 표시돼요.' : '다른 상태 필터를 눌러 보세요.') + '</p>';
    } else {
      html += items.map(cardHtml).join('');
    }
    list.innerHTML = html;
    if (state.loading && (state.items || []).length) list.setAttribute('aria-busy', 'true');
  }

  function findItem(orderId) {
    var out = null;
    (state.items || []).forEach(function (it) { if (it && it.orderId === orderId) out = it; });
    return out;
  }

  /* ---------- 목록 불러오기 ---------- */
  function load() {
    if (isDemo()) {
      state.source = 'demo'; state.items = demoRows(); state.loaded = true; state.loading = false; state.error = '';
      render();
      return Promise.resolve({ ok: true, demo: true, items: state.items });
    }
    if (state.loading && state.promise) return state.promise;
    var tok = adminToken();
    if (!tok) {
      state.loaded = true; state.loading = false; state.error = 'admin_required';
      render();
      return Promise.resolve({ ok: false, error: 'admin_required', status: 401 });
    }
    state.loading = true; state.error = '';
    render();
    var url = API + '/api/pay/orders?limit=' + LIMIT;
    var p;
    try {
      p = W.fetch(url, { method: 'GET', headers: { 'X-Admin-Token': tok }, cache: 'no-store', credentials: 'omit' });
    } catch (e0) {
      p = Promise.reject(e0);
    }
    state.promise = p
      .then(function (r) {
        return r.text().then(function (t) {
          var d = null; try { d = t ? JSON.parse(t) : null; } catch (e) {}
          return { status: r.status, body: d || {} };
        });
      })
      .then(function (x) {
        state.loading = false; state.promise = null;
        if (x.status === 401 || (x.body && x.body.error === 'admin_required')) {
          state.error = 'admin_required'; render();
          return { ok: false, status: 401, error: 'admin_required' };
        }
        if (x.status !== 200 || !x.body || x.body.ok !== true) {
          state.error = (x.body && x.body.error) || ('http_' + x.status); render();
          return { ok: false, status: x.status, error: state.error };
        }
        state.items = Array.isArray(x.body.items) ? x.body.items : [];
        try { state.total = Number(x.body.total != null ? x.body.total : state.items.length); } catch (e2) { state.total = state.items.length; }
        state.loaded = true; state.error = ''; state.at = Date.now();
        render();
        return { ok: true, items: state.items, total: state.total };
      })
      .catch(function () {
        state.loading = false; state.promise = null; state.error = 'network';
        render();
        return { ok: false, error: 'network' };
      });
    render();
    return state.promise;
  }

  /* ---------- 2단계 확인 모달 ---------- */
  function setFilter(f) {
    if (['all', 'done', 'canceled', 'pending'].indexOf(f) === -1) return;
    state.filter = f;
    render();
  }

  function openModal(orderId) {
    var it = findItem(orderId);
    if (!it) return false;
    if (String(it.status) !== 'done') { toastMsg('결제완료 상태의 주문만 취소할 수 있어요.'); return false; }
    var demo = state.source === 'demo';
    modal.open = true; modal.orderId = orderId; modal.prevFocus = D.activeElement || null;
    var m = $('po237Modal'); if (!m) return false;
    var txt = function (id, v) { var el = $(id); if (el) el.textContent = String(v == null ? '' : v); };
    txt('po237ModalOid', it.orderId);
    txt('po237ModalAmt', won(it.amount));
    var mpEl = $('po237ModalPass'); if (mpEl) { mpEl.textContent = it.passName || '—'; if (it.passId) mpEl.setAttribute('data-pass-id', String(it.passId)); else mpEl.removeAttribute('data-pass-id'); }
    txt('po237ModalAt', it.approvedAt ? fmtAt(it.approvedAt) : (it.createdAt ? fmtAt(it.createdAt) : '—'));
    var warn = $('po237ModalWarn'), wT = $('po237ModalWarnT'), wD = $('po237ModalWarnD');
    if (warn) warn.classList.toggle('is-demo', demo);
    if (demo) {
      if (wT) wT.textContent = '시연용 예시 · 실제 카드 환불은 진행되지 않음';
      if (wD) wD.textContent = '시연 화면이에요. 확인을 눌러도 토스페이먼츠 취소 요청은 보내지 않고 목록도 바뀌지 않아요.';
    } else {
      if (wT) wT.textContent = '실카드 환불 진행, 되돌릴 수 없음';
      if (wD) wD.textContent = '확인을 누르면 토스페이먼츠로 전액 취소를 요청해요. 카드사 사정에 따라 환불 반영까지 3~5영업일 걸릴 수 있어요.';
    }
    var db = $('po237ModalDemoBadge'); if (db) db.hidden = !demo;
    var err = $('po237ModalErr'); if (err) { err.hidden = true; err.textContent = ''; }
    var inp = $('po237Reason'); if (inp) inp.value = '';
    var fin = $('po237Confirm');
    if (fin) { fin.disabled = true; fin.textContent = demo ? '시연 확인 (실제 취소 없음)' : '전액 취소·환불 진행'; fin.setAttribute('aria-busy', 'false'); }
    m.hidden = false;
    try { D.documentElement.classList.add('po237-lock'); } catch (eL) {}
    try { if (inp) inp.focus(); } catch (eF) {}
    return true;
  }

  function closeModal() {
    var m = $('po237Modal'); if (m) m.hidden = true;
    modal.open = false; modal.orderId = '';
    try { D.documentElement.classList.remove('po237-lock'); } catch (eL) {}
    var prev = modal.prevFocus; modal.prevFocus = null;
    try { if (prev && prev.focus && D.contains(prev)) prev.focus(); } catch (eF) {}
  }

  function showModalErr(msg) {
    var err = $('po237ModalErr');
    if (err) { err.textContent = String(msg || ''); err.hidden = false; }
  }
  function clearModalErr() {
    var err = $('po237ModalErr');
    if (err) { err.hidden = true; err.textContent = ''; }
  }
  function syncConfirmBtn() {
    var inp = $('po237Reason'), fin = $('po237Confirm');
    if (!fin) return;
    var ok = !!(inp && String(inp.value || '').trim());
    fin.disabled = state.busy ? true : !ok;
  }
  function setBusy(b) {
    state.busy = !!b;
    var fin = $('po237Confirm');
    if (fin) {
      fin.textContent = b ? '처리 중…' : (state.source === 'demo' ? '시연 확인 (실제 취소 없음)' : '전액 취소·환불 진행');
      fin.disabled = b ? true : !(($('po237Reason') || {}).value || '').trim();
      fin.setAttribute('aria-busy', b ? 'true' : 'false');
    }
    var closes = D.querySelectorAll('#po237Modal [data-po237-modal-close]');
    for (var i = 0; i < closes.length; i++) { if (closes[i].tagName === 'BUTTON') closes[i].disabled = !!b; }
    var inp = $('po237Reason'); if (inp) inp.disabled = !!b;
    var qs = D.querySelectorAll('#po237Modal [data-po237-reason]');
    for (var j = 0; j < qs.length; j++) qs[j].disabled = !!b;
  }

  function applyCancelResult(orderId, res, reason) {
    var next = [];
    (state.items || []).forEach(function (it) {
      if (!it || it.orderId !== orderId) { next.push(it); return; }
      var n = {};
      for (var k in it) if (Object.prototype.hasOwnProperty.call(it, k)) n[k] = it[k];
      var cancels = Array.isArray(it.cancels) ? it.cancels.slice() : [];
      cancels.push({
        cancelAmount: Number(res.canceledAmount != null ? res.canceledAmount : it.amount) || 0,
        cancelReason: String(reason || ''),
        canceledAt: String(res.canceledAt || ''),
        cancelStatus: 'DONE', by: 'admin'
      });
      n.cancels = cancels;
      n.status = String(res.status || '') === 'PARTIAL_CANCELED' ? 'partial_canceled' : 'canceled';
      n.tossStatus = String(res.status || n.tossStatus || '');
      n.balanceAmount = Number(res.balanceAmount != null ? res.balanceAmount : 0) || 0;
      next.push(n);
    });
    state.items = next;
  }

  function confirmCancel() {
    if (state.busy || !modal.open) return;
    var orderId = modal.orderId;
    var it = findItem(orderId);
    if (!it) { showModalErr(errText('order_not_found')); return; }
    var reasonEl = $('po237Reason');
    var reason = String((reasonEl && reasonEl.value) || '').trim();
    if (!reason) { showModalErr(errText('cancel_reason_required')); try { if (reasonEl) reasonEl.focus(); } catch (e) {} return; }
    if (isDemo() || state.source === 'demo') {
      /* 시연 모드 — 실제 /api/pay/cancel 호출 없음 · 목록 변화 없음 */
      closeModal();
      toastMsg('시연 모드예요. 실제 카드 취소·환불은 진행되지 않아요.');
      return;
    }
    var tok = adminToken();
    if (!tok) { showModalErr(errText('admin_required')); return; }
    clearModalErr();
    var amt = Number(it.amount) || 0;
    setBusy(true);
    var p;
    try {
      p = W.fetch(API + '/api/pay/cancel', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Admin-Token': tok },
        body: JSON.stringify({ orderId: orderId, cancelReason: reason }),
        cache: 'no-store', credentials: 'omit'
      });
    } catch (e0) { p = Promise.reject(e0); }
    p.then(function (r) {
      return r.text().then(function (t) { var d = null; try { d = t ? JSON.parse(t) : null; } catch (e) {} return { status: r.status, body: d || {} }; });
    }).then(function (x) {
      setBusy(false);
      if (x.status === 200 && x.body && x.body.ok === true) {
        applyCancelResult(orderId, x.body, reason);
        closeModal();
        toastMsg('전액 취소·환불 완료 · ' + orderId + ' · ' + won(amt));
        render();
        try { load(); } catch (eR) {}
        return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      showModalErr(errText(code, x.body));
    }).catch(function () {
      setBusy(false);
      showModalErr(errText('network'));
    });
  }

  /* ---------- 보일 때 자동 불러오기 (실서버 ops.html) ---------- */
  function visibleNow() {
    if (isDemo()) return true;
    var sec = $('adminPayOrdersSec237'); if (!sec) return false;
    if (sec.hasAttribute('hidden')) return false;
    if (sec.classList.contains('a104-hide') || sec.classList.contains('s88-off')) return false;
    var scr = $('screen-admin');
    if (!scr || !scr.classList.contains('is-active')) return false;
    if (!scr.classList.contains('adm104-open')) return false;
    var host = $('adminSeg88');
    var tab = host && host.getAttribute('data-s88-tab');
    if (tab && tab !== 'settle') return false;
    return true;
  }
  function maybeAutoLoad() {
    try {
      if (isDemo()) return;
      var v = visibleNow();
      if (v && !lastVisible) { lastVisible = true; load(); }
      else if (!v) { lastVisible = false; }
    } catch (eMA) {}
  }
  function scheduleCheck() {
    if (checkQueued) return;
    checkQueued = true;
    setTimeout(function () { checkQueued = false; try { maybeAutoLoad(); } catch (e) {} }, 40);
  }

  /* ---------- 이벤트 ---------- */
  function onDocClick(e) {
    var t = e.target; if (!t || !t.closest) return;
    var fb = t.closest('[data-po237-filter]');
    if (fb) { e.preventDefault(); setFilter(fb.getAttribute('data-po237-filter')); return; }
    var cf = t.closest('[data-po237-cancel]');
    if (cf) { e.preventDefault(); openModal(cf.getAttribute('data-po237-cancel')); return; }
    var qr = t.closest('#po237Modal [data-po237-reason]');
    if (qr) {
      e.preventDefault();
      var inp = $('po237Reason'); if (inp) { inp.value = qr.getAttribute('data-po237-reason') || ''; try { inp.focus(); } catch (x) {} }
      clearModalErr(); syncConfirmBtn(); return;
    }
    if (t.closest('#po237Confirm')) { e.preventDefault(); confirmCancel(); return; }
    if (t.closest('#po237Refresh')) {
      e.preventDefault();
      if (state.loading) return;
      if (isDemo()) { load(); toastMsg('시연 예시를 다시 불러왔어요. 실제 결제 내역은 조회하지 않아요.'); return; }
      load();
      return;
    }
    if (t.closest('#po237Modal [data-po237-modal-close]')) {
      if (state.busy) return;
      e.preventDefault(); closeModal(); return;
    }
    if (t.closest('#adminSeg88 [data-s88="admin:settle"]') || t.closest('[data-a104-open="pay"]')) setTimeout(maybeAutoLoad, 80);
  }
  function onDocInput(e) {
    if (e.target && e.target.id === 'po237Reason') { clearModalErr(); syncConfirmBtn(); }
  }
  function onKeyDown(e) {
    if (!modal.open) return;
    if (e.key === 'Escape' || e.key === 'Esc') {
      if (state.busy) return;
      e.preventDefault(); closeModal(); return;
    }
    if (e.key === 'Tab') {
      var m = $('po237Modal'); if (!m) return;
      var f = m.querySelectorAll('button:not([disabled]), input:not([disabled]), a[href]');
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && D.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && D.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  }

  function init() {
    if (!$('adminPayOrdersSec237')) return;
    D.addEventListener('click', onDocClick, true);
    D.addEventListener('input', onDocInput, true);
    D.addEventListener('keydown', onKeyDown, true);
    if (isDemo()) {
      state.source = 'demo'; state.items = demoRows(); state.loaded = true;
      var note = $('po237Note');
      if (note) note.textContent = '* 시연용 예시예요. 실제 토스 결제 조회·취소 요청을 보내지 않아요.';
      render();
      return;
    }
    render();
    try {
      if (W.MutationObserver) {
        var mo = new W.MutationObserver(scheduleCheck);
        var a = $('adminSeg88'); if (a) mo.observe(a, { attributes: true, attributeFilter: ['data-s88-tab', 'class'] });
        var s = $('adminPayOrdersSec237'); if (s) mo.observe(s, { attributes: true, attributeFilter: ['class', 'hidden'] });
        var sc = $('screen-admin'); if (sc) mo.observe(sc, { attributes: true, attributeFilter: ['class', 'data-s88-tab'] });
      }
    } catch (eM) {}
    setTimeout(maybeAutoLoad, 400); setTimeout(maybeAutoLoad, 1200); setTimeout(maybeAutoLoad, 2200);
    try { W.addEventListener('load', scheduleCheck); } catch (eL) {}
  }

  try {
    W.__ttokttokPay237 = {
      version: 'v238',
      state: function () { return { source: state.source, items: state.items.slice(), total: state.total, loaded: state.loaded, loading: state.loading, filter: state.filter, error: state.error, busy: state.busy, modalOpen: modal.open, modalOrderId: modal.orderId, at: state.at }; },
      load: load, render: render, setFilter: setFilter, filterMatch: filterMatch, statusLabel: statusLabel,
      openModal: openModal, closeModal: closeModal, confirmCancel: confirmCancel, errText: errText,
      visibleNow: visibleNow, maybeAutoLoad: maybeAutoLoad, demoRows: demoRows, won: won, fmtAt: fmtAt, adminToken: adminToken
    };
  } catch (eX) {}

  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', init);
  else init();
})();

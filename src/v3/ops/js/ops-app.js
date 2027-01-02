/* ==========================================================================
   똑똑쌤 v253 — 운영 콘솔 앱 셸: 탭바 · 해시 라우팅 · 시트 · 이벤트 · 부팅
   · 5탭 캡슐 바: 오늘 · 배정 · 상담 · 정산 · 더보기
   · 해시: #screen=admin[&tab=pay][&sub=ledger] · #screen=tp-home
   ========================================================================== */
(function () {
  'use strict';
  var W = window, D = document, OPS = W.OPS;
  if (!OPS) return;
  var esc = OPS.esc, icon = OPS.icon;
  var TABS = ['today', 'assign', 'consult', 'pay', 'more'];

  function scrollTop() { try { var s = D.getElementById('opsScroll'); if (s) s.scrollTop = 0; } catch (e) {} }
  function appEl() { return D.getElementById('opsApp'); }

  /* ---------- 탭바 ---------- */
  function tabItem(key, label, ic, cur, badge) {
    return '<button class="tab" type="button" role="tab" data-tab="' + key + '" aria-selected="' + (cur === key ? 'true' : 'false') + '" aria-label="' + label + '">'
      + icon(ic, { size: 24 }) + '<span>' + label + '</span>'
      + (badge > 0 ? '<b class="tab-badge">' + (badge > 99 ? '99+' : badge) + '</b>' : '')
      + '</button>';
  }
  function tabbarHtml(cur) {
    var st = OPS.state;
    var assignBadge = 0, consultBadge = 0;
    if (st.intake.loaded) {
      var items = st.intake.items || [];
      assignBadge = items.filter(function (it) { return it && OPS.isWaitStatus(it.status) && (it.kind === 'teacher' || !OPS.isConsult(it)); }).length;
      consultBadge = items.filter(function (it) { return it && it.kind !== 'teacher' && OPS.isConsult(it) && it.status === 'received'; }).length;
    }
    return tabItem('today', '오늘', 'sun', cur, 0)
      + tabItem('assign', '배정', 'calendar', cur, assignBadge)
      + tabItem('consult', '상담', 'chat', cur, consultBadge)
      + tabItem('pay', '정산', 'card', cur, 0)
      + tabItem('more', '더보기', 'grid', cur, 0);
  }

  /* ---------- 메인 렌더 ---------- */
  OPS.render = function () {
    var st = OPS.state;
    var app = appEl(); if (!app) return;
    var screen = D.getElementById('opsScreen');
    var tabbar = D.getElementById('opsTabbar');
    if (!app || !screen || !tabbar) return;

    if (st.route === 'tp-home') {
      /* v253 — 선생님 페이지 5탭(오늘·일정·환자·정산·내 정보) · 미인증이면 선생님 OTP 게이트 */
      if (OPS.tpRender) { OPS.tpRender(); return; }
      app.setAttribute('data-screen', 'teacher');
      app.classList.add('no-tabbar');
      tabbar.classList.remove('on'); tabbar.innerHTML = '';
      screen.setAttribute('data-tab', 'teacher');
      screen.innerHTML = OPS.teacherHtml();
      return;
    }
    if (!OPS.isAdmin()) {
      app.setAttribute('data-screen', 'gate');
      app.classList.add('no-tabbar');
      tabbar.classList.remove('on'); tabbar.innerHTML = '';
      screen.setAttribute('data-tab', 'gate');
      screen.innerHTML = OPS.gateHtml();
      OPS.gateBind();
      return;
    }
    app.classList.remove('no-tabbar');
    var tab = TABS.indexOf(st.tab) >= 0 ? st.tab : 'today';
    if (st.sub && OPS.SUBS.indexOf(st.sub) === -1) st.sub = '';
    app.setAttribute('data-screen', st.sub || tab);
    tabbar.innerHTML = tabbarHtml(st.sub && tab !== 'pay' && tab !== 'more' ? tab : tab);
    tabbar.classList.add('on');
    var html = '';
    if (st.sub) html = OPS.subHtml(st.sub);
    else if (tab === 'today') html = OPS.todayHtml();
    else if (tab === 'assign') html = OPS.assignHtml();
    else if (tab === 'consult') html = OPS.consultHtml();
    else if (tab === 'pay') html = OPS.payHtml();
    else html = OPS.moreHtml();
    screen.setAttribute('data-tab', st.sub || tab);
    screen.innerHTML = html;
  };

  /* ---------- 해시 라우팅 ---------- */
  function parseHash() {
    var h = String(W.location.hash || '').replace(/^#/, '');
    var q = {};
    h.split('&').forEach(function (kv) {
      if (!kv) return;
      var i = kv.indexOf('=');
      if (i < 0) q[kv] = '';
      else { try { q[decodeURIComponent(kv.slice(0, i))] = decodeURIComponent(kv.slice(i + 1)); } catch (e) {} }
    });
    return q;
  }
  OPS.syncFromHash = function () {
    var q = parseHash(), st = OPS.state;
    if (q.screen === 'tp-home') { st.route = 'tp-home'; if (OPS.tp && q.tab && OPS.TP_TABS && OPS.TP_TABS.indexOf(q.tab) >= 0) OPS.tp.tab = q.tab; return; }
    st.route = 'admin';
    if (q.tab && TABS.indexOf(q.tab) >= 0) st.tab = q.tab;
    if (q.sub && OPS.SUBS.indexOf(q.sub) >= 0) {
      st.sub = q.sub;
      if (!q.tab) st.tab = q.sub === 'ledger' ? 'pay' : 'more';
    } else st.sub = '';
  };
  function writeHash() {
    var st = OPS.state;
    var h;
    if (st.route === 'tp-home') h = '#screen=tp-home' + (OPS.tp && OPS.tp.tab && OPS.tp.tab !== 'today' ? '&tab=' + OPS.tp.tab : '');
    else {
      h = '#screen=admin';
      if (st.tab !== 'today' || st.sub) h += '&tab=' + st.tab;
      if (st.sub) h += '&sub=' + st.sub;
    }
    if (W.location.hash !== h) {
      try { W.history.replaceState(null, '', W.location.pathname + W.location.search + h); }
      catch (e) { W.location.hash = h; }
    }
  }

  OPS.writeHashFor = function () { writeHash(); };
  OPS.loadForView = function () {
    var st = OPS.state;
    if (st.route === 'tp-home') { if (OPS.tpEnter) OPS.tpEnter(); return; }
    if (!OPS.isAdmin()) return;
    OPS.loadIntake(false);
    OPS.loadOrders(false);
    if (st.tab === 'more' || st.sub) { OPS.loadReviews(false); OPS.loadTeachers(false); OPS.loadStaff(false); }
  };
  OPS.loadForSub = function (name) {
    if (name === 'teacher') OPS.loadTeachers(false);
    else if (name === 'reviews') OPS.loadReviews(false);
    else if (name === 'staff') OPS.loadStaff(false);
    else if (name === 'ledger') OPS.loadPoints(false);
    else if (name === 'tools') OPS.loadHealth(false);
  };

  OPS.setTab = function (tab) {
    var st = OPS.state;
    if (TABS.indexOf(tab) === -1) return;
    st.route = 'admin';
    st.tab = tab; st.sub = '';
    writeHash();
    OPS.render();
    scrollTop();
    OPS.loadForView();
  };
  OPS.openSub = function (name) {
    var st = OPS.state;
    if (OPS.SUBS.indexOf(name) === -1) return;
    if (!OPS.isAdmin()) { st.route = 'admin'; st.tab = 'today'; writeHash(); OPS.render(); return; }
    st.route = 'admin';
    st.sub = name;
    if (name === 'ledger') st.tab = 'pay'; else if (st.tab !== 'more') st.tab = 'more';
    writeHash();
    OPS.render();
    scrollTop();
    OPS.loadForSub(name);
  };
  OPS.backSub = function () {
    var st = OPS.state;
    st.sub = '';
    writeHash();
    OPS.render();
    scrollTop();
  };

  /* ---------- 시트 ---------- */
  function sheetEls() {
    return {
      wrap: D.getElementById('opsSheet'), dim: D.getElementById('opsSheetDim'), title: D.getElementById('opsSheetTitle'),
      body: D.getElementById('opsSheetBody'), foot: D.getElementById('opsSheetFoot')
    };
  }
  function modelFor(type, id) {
    if (type && type.indexOf('tp-') === 0 && OPS.tpSheetModel) return OPS.tpSheetModel(type, id);
    if (type === 'intake') return OPS.intakeSheetModel(id);
    if (type === 'order') return OPS.orderSheetModel(id);
    if (type === 'cancel') return OPS.cancelSheetModel(id);
    if (type === 'chat') return OPS.chatSheetModel(id);
    if (type === 'teacher') return OPS.approvedTeacherSheetModel(id);
    if (type === 'staff-add') return OPS.staffAddSheetModel();
    if (type === 'staff-remove') return OPS.staffRemoveSheetModel(id);
    if (type === 'visits') {
      var vm = OPS.visitsSheetModel();
      var h1 = vm.items.length
        ? '<div class="op-list" style="padding:0">' + vm.items.map(function (it) { return OPS.intakeRowHtml(it).replace('op-row', 'op-row'); }).join('') + '</div>'
        : '<div class="op-empty" style="margin:0">' + '<div class="e-ic">' + icon('calendar', { size: 24 }) + '</div><b>' + esc(vm.empty) + '</b><p>' + esc(vm.emptySub) + '</p></div>';
      var f1 = '<button class="btn soft" type="button" data-goto="assign" data-goto-seg="done">배정 탭에서 확정 예약 보기</button>';
      return { title: vm.title, html: h1, foot: f1 };
    }
    if (type === 'pending') {
      var pm = OPS.pendingSheetModel();
      var h2 = '<div class="op-list" style="padding:0">' + pm.rows.map(function (r) {
        return '<button class="op-row" type="button" data-goto="' + r.tab + '" data-goto-seg="' + (r.seg || '') + '">'
          + '<span class="r-top"><span class="r-name" style="font-size:var(--fs-15)">' + esc(r.label) + '</span>'
          + '<span class="op-status ' + (r.n ? 'is-blue' : 'is-gray') + '" style="margin-left:auto">' + r.n + '건</span></span>'
          + '<span class="r-line" style="white-space:normal;display:block">' + esc(r.sub) + '</span></button>';
      }).join('') + '</div>';
      return { title: pm.title, html: h2, foot: '' };
    }
    return { title: '', html: '', foot: '' };
  }
  function bindSheetInputs() {
    var type = OPS.state.sheet.type;
    if (type && type.indexOf('tp-') === 0 && OPS.tpBindSheet) { OPS.tpBindSheet(type); return; }
    if (type === 'cancel') {
      var ta = D.getElementById('opsCancelReason');
      if (ta) {
        ta.addEventListener('input', function () { OPS.setSheetError(''); OPS.syncCancelBtn(); });
        OPS.syncCancelBtn();
      }
    }
    if (type === 'chat') {
      var inp = D.getElementById('opsChatReply');
      var btn = D.querySelector('#opsSheetBody [data-act="chat-send"]');
      if (inp) {
        var sync = function () { if (btn) btn.disabled = !String(inp.value || '').trim(); };
        inp.addEventListener('input', sync);
        inp.addEventListener('keydown', function (e) { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); OPS.sendChatReply(OPS.state.sheet.id); } });
        sync();
      }
    }
    if (type === 'staff-add') {
      var ph = D.getElementById('opsStaffPhone');
      if (ph) ph.addEventListener('input', function () {
        var fmt = OPS.fmtPhoneInput(ph.value);
        if (ph.value !== fmt) ph.value = fmt;
      });
    }
  }
  OPS.renderSheet = function () {
    var st = OPS.state;
    if (!st.sheet.open) return;
    var els = sheetEls();
    if (!els.wrap) return;
    var m = modelFor(st.sheet.type, st.sheet.id) || {};
    if (els.title) els.title.textContent = m.title || '';
    if (els.body) els.body.innerHTML = m.html || '';
    if (els.foot) {
      els.foot.innerHTML = m.foot || '';
      els.foot.hidden = !m.foot;
    }
    bindSheetInputs();
  };
  OPS.openSheet = function (type, id) {
    var st = OPS.state;
    st.sheet.open = true; st.sheet.type = type; st.sheet.id = id == null ? '' : String(id);
    st.sheet.prevFocus = D.activeElement || null;
    var els = sheetEls();
    if (!els.wrap) return;
    els.wrap.setAttribute('aria-hidden', 'false');
    OPS.renderSheet();
    /* v254 — 새 시트를 열면 본문 스크롤을 맨 위로(이전 시트에서 내려온 위치가 남아 윗부분이 잘리지 않게) */
    try { var sb0 = D.getElementById('opsSheetBody'); if (sb0) sb0.scrollTop = 0; } catch (e0) {}
    els.wrap.classList.add('on');
    try { requestAnimationFrame(function () { els.wrap.classList.add('show'); }); } catch (e) { els.wrap.classList.add('show'); }
    try {
      var sh = els.wrap.querySelector('.sheet');
      if (sh) { sh.setAttribute('tabindex', '-1'); sh.focus({ preventScroll: true }); }
    } catch (e2) {}
  };
  OPS.closeSheet = function () {
    var st = OPS.state;
    var els = sheetEls();
    st.sheet.open = false; st.sheet.type = ''; st.sheet.id = '';
    if (els.wrap) {
      els.wrap.classList.remove('show');
      els.wrap.setAttribute('aria-hidden', 'true');
      try { setTimeout(function () { if (!OPS.state.sheet.open) els.wrap.classList.remove('on'); }, 280); } catch (e) {}
    }
    var prev = st.sheet.prevFocus; st.sheet.prevFocus = null;
    try { if (prev && prev.focus && D.contains(prev)) prev.focus(); } catch (e2) {}
  };

  /* ---------- 로그인 후 콘솔 열기 ---------- */
  OPS.bootConsole = function () {
    var st = OPS.state;
    st.route = 'admin';
    st.sessionExpired = false; st.gateNotice = '';
    if (TABS.indexOf(st.tab) === -1) st.tab = 'today';
    st.intake.loaded = false; st.intake.items = []; st.intake.error = '';
    st.orders.loaded = false; st.orders.items = []; st.orders.error = '';
    st.reviews.loaded = false; st.reviews.items = []; st.reviews.error = '';
    st.chats = {};
    writeHash();
    OPS.render();
    scrollTop();
    OPS.loadIntake(true);
    OPS.loadOrders(true);
    OPS.loadReviews(false);
    OPS.loadTeachers(false);
  };

  /* ---------- 클릭 위임 ---------- */
  function handleClick(e) {
    var t = e.target;
    if (!t || !t.closest) return;

    /* 시트 닫기 */
    if (t.closest('#opsSheetClose') || (t.id === 'opsSheetDim')) { e.preventDefault(); OPS.closeSheet(); return; }
    if (t.closest('#opsSheet') && t.classList && t.classList.contains('sheet-dim')) { e.preventDefault(); OPS.closeSheet(); return; }

    /* v253 — 선생님 페이지 클릭 위임(탭·달력·시트·동작) */
    if (OPS.tpClick && OPS.tpClick(e, t)) return;

    var tabEl = t.closest('[data-tab]');
    if (tabEl && tabEl.classList.contains('tab')) { e.preventDefault(); OPS.setTab(tabEl.getAttribute('data-tab')); return; }
    var subEl = t.closest('[data-sub]');
    if (subEl) { e.preventDefault(); OPS.closeSheet(); OPS.openSub(subEl.getAttribute('data-sub')); return; }
    var segA = t.closest('[data-seg-assign]');
    if (segA) { e.preventDefault(); OPS.state.segAssign = segA.getAttribute('data-seg-assign'); OPS.render(); return; }
    var segP = t.closest('[data-seg-pay]');
    if (segP) { e.preventDefault(); OPS.state.segPay = segP.getAttribute('data-seg-pay'); OPS.render(); return; }
    var segR = t.closest('[data-seg-reviews]');
    if (segR) { e.preventDefault(); OPS.state.segReviews = segR.getAttribute('data-seg-reviews'); OPS.render(); return; }
    var gotoEl = t.closest('[data-goto]');
    if (gotoEl) {
      e.preventDefault();
      var gtab = gotoEl.getAttribute('data-goto');
      var gseg = gotoEl.getAttribute('data-goto-seg') || '';
      OPS.closeSheet();
      if (gtab === 'assign' && gseg) OPS.state.segAssign = gseg;
      if (gtab === 'pay') OPS.state.segPay = gseg || 'all';
      OPS.setTab(gtab);
      return;
    }

    var oi = t.closest('[data-open-intake]');
    if (oi) { e.preventDefault(); OPS.openSheet('intake', oi.getAttribute('data-open-intake')); return; }
    var ot = t.closest('[data-open-thread]');
    if (ot) {
      e.preventDefault();
      var tid = ot.getAttribute('data-open-thread');
      var ttype = ot.getAttribute('data-thread-type');
      if (ttype === 'chat') { OPS.openSheet('chat', tid); OPS.loadChat(tid, true).then(function () { OPS.renderSheet(); }); }
      else OPS.openSheet('intake', tid);
      return;
    }
    var oo = t.closest('[data-open-order]');
    if (oo) { e.preventDefault(); OPS.openSheet('order', oo.getAttribute('data-open-order')); return; }
    var oc = t.closest('[data-open-cancel]');
    if (oc) { e.preventDefault(); OPS.openSheet('cancel', oc.getAttribute('data-open-cancel')); return; }
    var otea = t.closest('[data-open-teacher]');
    if (otea) { e.preventDefault(); OPS.openSheet('teacher', otea.getAttribute('data-open-teacher')); return; }

    var ss = t.closest('[data-set-status]');
    if (ss) {
      e.preventDefault();
      var sheetId = OPS.state.sheet.id;
      var it = OPS.findIntake(sheetId);
      if (it) OPS.changeIntakeStatus(it.kind === 'teacher' ? 'teacher' : 'booking', it.id, ss.getAttribute('data-set-status'));
      return;
    }
    var cr = t.closest('[data-cancel-reason]');
    if (cr) {
      e.preventDefault();
      var ta = D.getElementById('opsCancelReason');
      if (ta) { ta.value = cr.getAttribute('data-cancel-reason'); ta.focus(); }
      OPS.setSheetError(''); OPS.syncCancelBtn();
      return;
    }
    var rv = t.closest('[data-review-set]');
    if (rv) { e.preventDefault(); OPS.setReviewStatus(rv.getAttribute('data-review-id'), rv.getAttribute('data-review-set')); return; }
    var sr = t.closest('[data-staff-remove]');
    if (sr) { e.preventDefault(); OPS.openSheet('staff-remove', sr.getAttribute('data-staff-remove')); return; }
    var nd = t.closest('[data-notice-del]');
    if (nd) { e.preventDefault(); OPS.deleteNotice(nd.getAttribute('data-notice-del')); return; }

    var actEl = t.closest('[data-act]');
    if (!actEl) return;
    var act = actEl.getAttribute('data-act');
    if (act === 'refresh') {
      e.preventDefault();
      OPS.toast('새로고침하고 있어요');
      OPS.loadIntake(true); OPS.loadOrders(true);
      if (OPS.state.tab === 'more' || OPS.state.sub) { OPS.loadReviews(true); OPS.loadTeachers(true); }
      if (OPS.state.sub) OPS.loadForSub(OPS.state.sub);
      return;
    }
    if (act === 'relogin') { e.preventDefault(); OPS.logout(); OPS.gateReset('다시 로그인해 주세요.'); OPS.render(); return; }
    if (act === 'logout') { e.preventDefault(); OPS.logout(); OPS.gateReset('로그아웃했어요.'); writeHash(); OPS.render(); scrollTop(); return; }
    if (act === 'sub-back') { e.preventDefault(); OPS.backSub(); return; }
    if (act === 'today-visits') { e.preventDefault(); OPS.openSheet('visits', ''); return; }
    if (act === 'today-pending') { e.preventDefault(); OPS.openSheet('pending', ''); return; }
    if (act === 'today-pay') { e.preventDefault(); OPS.closeSheet(); OPS.setTab('pay'); return; }
    if (act === 'reload-teachers') { e.preventDefault(); OPS.loadTeachers(true); return; }
    if (act === 'reload-reviews') { e.preventDefault(); OPS.loadReviews(true); return; }
    if (act === 'reload-staff') { e.preventDefault(); OPS.loadStaff(true); return; }
    if (act === 'reload-points') { e.preventDefault(); OPS.loadPoints(true); return; }
    if (act === 'reload-health') { e.preventDefault(); OPS.loadHealth(true); return; }
    if (act === 'staff-add') { e.preventDefault(); OPS.openSheet('staff-add', ''); return; }
    if (act === 'staff-add-submit') { e.preventDefault(); OPS.staffAddSubmit(); return; }
    if (act === 'staff-remove-confirm') { e.preventDefault(); OPS.staffRemoveConfirm(actEl.getAttribute('data-staff')); return; }
    if (act === 'cancel-confirm') { e.preventDefault(); OPS.confirmCancel(actEl.getAttribute('data-order')); return; }
    if (act === 'chat-send') { e.preventDefault(); OPS.sendChatReply(actEl.getAttribute('data-booking')); return; }
    if (act === 'export-json') { e.preventDefault(); OPS.exportBackup(); return; }
    if (act === 'audit-clear') { e.preventDefault(); OPS.clearAudit(); return; }
    if (act === 'notice-save') {
      e.preventDefault();
      var ti = D.getElementById('opsNoticeTitle'), bo = D.getElementById('opsNoticeBody'), au = D.getElementById('opsNoticeAud');
      OPS.saveNotice(ti && ti.value, bo && bo.value, au && au.value);
      return;
    }
    if (act === 'teacher-back') {
      e.preventDefault();
      if (OPS.isAdmin()) { W.location.hash = '#screen=admin&tab=more'; }
      else W.location.href = 'index.html?v=257';
      return;
    }
  }

  /* ---------- 부팅 ---------- */
  OPS.boot = function () {
    OPS.syncFromHash();
    var st = OPS.state;
    if (st.route === 'tp-home') { OPS.render(); if (OPS.tpEnter) OPS.tpEnter(); return; }
    if (!OPS.isAdmin()) { OPS.render(); return; }
    OPS.render();
    OPS.loadIntake(false);
    OPS.loadOrders(false);
    if (st.tab === 'more' || st.sub) { OPS.loadReviews(false); OPS.loadTeachers(false); }
    if (st.sub) OPS.loadForSub(st.sub);
    OPS.verifyAdminSession();
  };

  D.addEventListener('click', handleClick, false);
  D.addEventListener('keydown', function (e) {
    if ((e.key === 'Escape' || e.key === 'Esc') && OPS.state.sheet.open) { e.preventDefault(); OPS.closeSheet(); }
  });
  W.addEventListener('hashchange', function () {
    var before = OPS.state.route + '|' + OPS.state.tab + '|' + OPS.state.sub;
    OPS.syncFromHash();
    var after = OPS.state.route + '|' + OPS.state.tab + '|' + OPS.state.sub;
    if (before !== after) {
      OPS.closeSheet();
      OPS.render();
      scrollTop();
      if (OPS.state.route === 'admin' && OPS.isAdmin()) {
        OPS.loadForView();
        if (OPS.state.sub) OPS.loadForSub(OPS.state.sub);
      } else if (OPS.state.route === 'tp-home' && OPS.tpEnter) {
        OPS.tpEnter();
      }
    }
  });
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', OPS.boot);
  else OPS.boot();
})();

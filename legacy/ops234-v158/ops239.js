/* 똑똑쌤 v239 — 운영 콘솔 더보기: 관리자 스태프(공동 관리자) 관리
   · GET    /api/admin/staff (X-Admin-Token) → 오너 1명 + 스태프 목록·요약·이력
   · POST   /api/admin/staff {name, phone, roleLabel} (X-Admin-Token · 오너 전용)
   · DELETE /api/admin/staff {id | phone}             (X-Admin-Token · 오너 전용)
   · demo.html(__TT_DEMO156__) 에서는 /api/admin/staff 를 한 번도 호출하지 않고
     '시연용 예시 · 실제 권한 변경 아님' 배지 아래 예시 데이터로만 동작한다. */
(function () {
  'use strict';
  var D = document, W = window;
  var API = 'https://49-247-132-133.sslip.io';
  var ADMIN_KEY = 'ttokttok_admin_session_v1';
  var ROLE_LIST = ['운영 스태프', 'CS·배정', '정산'];

  function $(id) { return D.getElementById(String(id).replace('#', '')); }
  function isDemo() { return !!W.__TT_DEMO156__; }
  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function digits(v) { return String(v == null ? '' : v).replace(/[^0-9]/g, ''); }
  function normPhone(v) {
    var d = digits(v);
    if (/^82/.test(d) && d.charAt(2) === '1') d = '0' + d.slice(2);
    if (d.charAt(0) !== '0' && d.length === 10) d = '0' + d;
    return d;
  }
  function fmtPhoneInput(v) {
    var d = digits(v).slice(0, 11);
    if (d.length > 7) return d.slice(0, 3) + '-' + d.slice(3, 7) + '-' + d.slice(7);
    if (d.length > 3) return d.slice(0, 3) + '-' + d.slice(3);
    return d;
  }
  function fmtAt(iso) {
    var s = String(iso || '').trim();
    if (!s) return '';
    var m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(s);
    if (m) return m[1] + '.' + m[2] + '.' + m[3] + ' ' + m[4] + ':' + m[5];
    return s.replace('T', ' ').slice(0, 16);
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

  function demoOwner() {
    return { id: 'owner', name: '임현수', phoneMasked: '010-****-8577', roleLabel: '대표', addedAt: '', active: true, owner: true };
  }
  function demoStaff() {
    return [
      { id: 'ST261229-DEMO1', name: '김하늘', phoneMasked: '010-****-2041', roleLabel: 'CS·배정', active: true, addedAt: '2026-12-29T10:20:00+09:00', owner: false, revokedAt: '' },
      { id: 'ST261228-DEMO2', name: '박지원', phoneMasked: '010-****-7788', roleLabel: '정산', active: true, addedAt: '2026-12-28T14:05:00+09:00', owner: false, revokedAt: '' }
    ];
  }
  function demoCandidates() {
    return [
      { name: '김하늘', phone: '01000002041', roleLabel: 'CS·배정' },
      { name: '박지원', phone: '01000007788', roleLabel: '정산' }
    ];
  }

  var state = {
    source: 'live', owner: null, staff: [], summary: { ownerCount: 1, staffCount: 0 }, viewer: { owner: true },
    loaded: false, loading: false, error: '', busy: false, promise: null, candidates: [], history: []
  };
  var addModal = { open: false, role: '운영 스태프', prevFocus: null };
  var rmModal = { open: false, id: '', name: '', prevFocus: null };
  var lastVisible = false;
  var checkQueued = false;

  function activeStaff() { return (state.staff || []).filter(function (s) { return s && s.active === true; }); }
  function inactiveStaff() { return (state.staff || []).filter(function (s) { return s && s.active !== true; }); }
  function isOwnerViewer() { return !!(state.viewer && state.viewer.owner === true); }

  function rowHtml(s) {
    var active = s && s.active === true;
    if (s && s.owner) {
      return '<article class="staff239-row is-owner" role="listitem" data-staff239-row="owner" data-staff239-id="owner">'
        + '<span class="staff239-av is-owner" aria-hidden="true"><svg class="ic"><use href="#i-shield-check"></use></svg></span>'
        + '<div class="staff239-main"><div class="staff239-topline"><b class="staff239-name">' + esc(s.name || '대표') + '</b>'
        + '<span class="staff239-badge is-owner">대표 · 삭제 불가</span></div>'
        + '<p class="staff239-meta">' + esc(s.phoneMasked || '') + ' · ' + esc(s.roleLabel || '대표') + ' · 오너</p></div>'
        + '</article>';
    }
    var id = String((s && s.id) || '');
    var badge = active ? '<span class="staff239-badge is-active">활성</span>' : '<span class="staff239-badge is-off">해제됨</span>';
    var meta = [s && s.phoneMasked, s && s.roleLabel, s && s.addedAt ? '추가 ' + fmtAt(s.addedAt) : ''].filter(function (x) { return !!x; }).join(' · ');
    var action = '';
    if (active) {
      action = isOwnerViewer()
        ? '<button class="staff239-remove" type="button" data-staff239-remove="' + esc(id) + '" aria-label="' + esc((s && s.name) || '') + ' 스태프 권한 해제">권한 해제</button>'
        : '<span class="staff239-onlyowner">대표만 해제 가능</span>';
    }
    return '<article class="staff239-row' + (active ? '' : ' is-off') + '" role="listitem" data-staff239-row="' + esc(active ? 'active' : 'inactive') + '" data-staff239-id="' + esc(id) + '">'
      + '<span class="staff239-av' + (active ? '' : ' is-off') + '" aria-hidden="true"><svg class="ic"><use href="#i-user"></use></svg></span>'
      + '<div class="staff239-main"><div class="staff239-topline"><b class="staff239-name">' + esc((s && s.name) || '') + '</b>' + badge + '</div>'
      + '<p class="staff239-meta">' + esc(meta) + '</p></div>' + action + '</article>';
  }

  function render() {
    var list = $('staff239List'); if (!list) return;
    var demo = state.source === 'demo';
    var badge = $('staff239DemoBadge'); if (badge) badge.hidden = !demo;
    var owner = state.owner || { id: 'owner', name: '임현수', phoneMasked: '010-****-8577', roleLabel: '대표', owner: true, active: true };
    var act = activeStaff();
    var inact = inactiveStaff();
    var oc = (state.summary && state.summary.ownerCount != null) ? state.summary.ownerCount : 1;
    var sc = act.length;
    var sum = $('staff239Summary');
    if (sum) sum.innerHTML = '<b>오너 ' + oc + '명</b><span class="sep" aria-hidden="true"></span><b>스태프 ' + sc + '명</b>'
      + (state.loading ? '<span class="staff239-loading">불러오는 중…</span>' : '');
    var addBtn = $('staff239AddBtn');
    if (addBtn) {
      var canAdd = isOwnerViewer() && state.loaded && !state.error;
      addBtn.disabled = !canAdd;
      addBtn.setAttribute('aria-disabled', canAdd ? 'false' : 'true');
      addBtn.textContent = isOwnerViewer() ? '+ 스태프 추가' : '대표만 추가 가능';
    }
    var note = $('staff239Note');
    if (note) {
      if (demo) note.textContent = '* 시연용 예시예요. 실제 권한 변경 요청을 보내지 않아요.';
      else if (!isOwnerViewer()) note.textContent = '* 스태프 추가·해제는 대표(오너)만 할 수 있어요. 이 번호는 스태프 권한으로 보고 있어요.';
      else note.textContent = '* 스태프 번호는 마스킹해서 보여 주고, 추가·해제 이력은 서버에 남아요.';
    }
    list.setAttribute('aria-busy', state.loading ? 'true' : 'false');
    var html = '';
    if (state.error && !state.loaded) {
      html += '<p class="staff239-state is-err" role="alert"><b>운영진 정보를 불러오지 못했어요</b>' + esc(errText(state.error)) + '</p>';
    } else if (state.loading && !state.loaded) {
      html += '<p class="staff239-state" role="status"><b>운영진 정보를 불러오는 중이에요</b>잠시만 기다려 주세요.</p>';
    } else if (!state.loaded && !state.error) {
      html += '<p class="staff239-state"><b>운영진 정보를 불러올 준비가 됐어요</b>잠시 후 자동으로 불러와요.</p>';
    } else {
      if (state.error) html += '<p class="staff239-errbar" role="alert">새로고침하지 못했어요. ' + esc(errText(state.error)) + '</p>';
      html += rowHtml(owner);
      html += act.map(rowHtml).join('');
      if (!act.length) html += '<p class="staff239-empty">아직 추가된 스태프가 없어요. ' + (isOwnerViewer() ? '‘+ 스태프 추가’로 공동 관리자를 등록해 보세요.' : '') + '</p>';
      if (inact.length) {
        html += '<p class="staff239-sec-label">해제된 스태프 ' + inact.length + '명</p>' + inact.map(rowHtml).join('');
      }
    }
    list.innerHTML = html;
  }

  function errText(code) {
    switch (String(code || '')) {
      case 'admin_required': return '관리자 인증이 필요해요(만료됐을 수 있어요). 다시 로그인한 뒤 시도해 주세요.';
      case 'owner_required': return '스태프 추가·해제는 대표(오너)만 할 수 있어요.';
      case 'name_required': return '이름을 2자 이상 입력해 주세요.';
      case 'invalid_phone': return '휴대폰 번호를 정확히 입력해 주세요(010-0000-0000).';
      case 'already_owner': return '대표 번호는 스태프로 추가할 수 없어요.';
      case 'already_staff': return '이미 등록된 스태프 번호예요.';
      case 'cannot_remove_owner': return '대표(오너) 번호는 해제할 수 없어요.';
      case 'staff_not_found': return '스태프를 찾지 못했어요. 목록을 새로고침해 주세요.';
      case 'already_inactive': return '이미 해제된 스태프예요.';
      case 'staff_id_required': return '해제할 스태프를 찾지 못했어요.';
      case 'network': return '서버에 닿지 못했어요. 네트워크를 확인한 뒤 다시 시도해 주세요.';
      default: {
        var c = String(code || '');
        if (/^http_\d+$/.test(c)) c = '';
        return '처리하지 못했어요' + (c ? ' (' + c + ')' : '') + '. 잠시 뒤 다시 시도해 주세요.';
      }
    }
  }

  function applyCandidatesFromIntake(items) {
    var out = [];
    (items || []).forEach(function (r) {
      if (!r || String(r.kind || '') !== 'teacher') return;
      var p = normPhone(r.phone || '');
      var n = String(r.name || '').trim();
      if (!p || p.length < 10 || n.length < 2) return;
      if (out.some(function (x) { return x.phone === p; })) return;
      out.push({ name: n, phone: p, roleLabel: r.field || '' });
    });
    return out.slice(0, 6);
  }

  function load() {
    if (isDemo()) {
      state.source = 'demo';
      state.owner = demoOwner();
      state.staff = demoStaff();
      state.candidates = demoCandidates();
      state.viewer = { owner: true };
      state.summary = { ownerCount: 1, staffCount: activeStaff().length };
      state.loaded = true; state.loading = false; state.error = '';
      render();
      return Promise.resolve({ ok: true, demo: true, staff: state.staff.slice() });
    }
    if (state.loading && state.promise) return state.promise;
    var tok = adminToken();
    if (!tok) {
      state.loaded = false; state.loading = false; state.error = 'admin_required';
      render();
      return Promise.resolve({ ok: false, error: 'admin_required', status: 401 });
    }
    state.loading = true; state.error = '';
    render();
    var p;
    try {
      p = W.fetch(API + '/api/admin/staff', { method: 'GET', headers: { 'X-Admin-Token': tok }, cache: 'no-store', credentials: 'omit' });
    } catch (e0) { p = Promise.reject(e0); }
    /* 등록된 선생님/멤버 후보 — 빠른 선택용(실패해도 조용히 무시) */
    try {
      W.fetch(API + '/api/intake/list?limit=100', { method: 'GET', headers: { 'X-Admin-Token': tok }, cache: 'no-store', credentials: 'omit' })
        .then(function (r2) { return r2.text(); })
        .then(function (t2) { var d2 = null; try { d2 = JSON.parse(t2 || 'null'); } catch (e2) {} state.candidates = applyCandidatesFromIntake((d2 && d2.items) || []); })
        .catch(function () {});
    } catch (eC) {}
    state.promise = p
      .then(function (r) {
        return r.text().then(function (t) { var d = null; try { d = t ? JSON.parse(t) : null; } catch (e) {} return { status: r.status, body: d || {} }; });
      })
      .then(function (x) {
        state.loading = false; state.promise = null;
        if (x.status === 401 || (x.body && x.body.error === 'admin_required')) {
          state.error = 'admin_required'; state.loaded = false; render();
          return { ok: false, status: 401, error: 'admin_required' };
        }
        if (x.status !== 200 || !x.body || x.body.ok !== true) {
          state.error = (x.body && x.body.error) || ('http_' + x.status); state.loaded = false; render();
          return { ok: false, status: x.status, error: state.error };
        }
        state.owner = x.body.owner || state.owner;
        state.staff = Array.isArray(x.body.staff) ? x.body.staff : [];
        state.summary = x.body.summary || { ownerCount: 1, staffCount: activeStaff().length };
        state.viewer = x.body.viewer || { owner: false };
        state.history = Array.isArray(x.body.history) ? x.body.history : [];
        state.loaded = true; state.error = '';
        render();
        return { ok: true, staff: state.staff, summary: state.summary, viewer: state.viewer };
      })
      .catch(function () {
        state.loading = false; state.promise = null; state.error = 'network';
        render();
        return { ok: false, error: 'network' };
      });
    render();
    return state.promise;
  }

  /* ---------- 추가 모달 ---------- */
  function syncAddSubmit() {
    var nameEl = $('staff239Name'), phoneEl = $('staff239Phone'), btn = $('staff239Submit');
    if (!btn) return;
    var n = String((nameEl && nameEl.value) || '').trim();
    var p = normPhone((phoneEl && phoneEl.value) || '');
    var ok = n.length >= 2 && p.length >= 10 && p.length <= 11;
    btn.disabled = state.busy ? true : !ok;
    btn.textContent = state.busy ? '추가 중…' : (state.source === 'demo' ? '예시로 추가' : '스태프 추가');
    btn.setAttribute('aria-busy', state.busy ? 'true' : 'false');
  }
  function setAddErr(msg) {
    var el = $('staff239ModalErr');
    if (!el) return;
    if (!msg) { el.hidden = true; el.textContent = ''; return; }
    el.textContent = String(msg); el.hidden = false;
  }
  function renderQuick() {
    var wrap = $('staff239QuickWrap'), box = $('staff239Quick');
    if (!wrap || !box) return;
    var cands = (state.candidates || []).slice(0, 6);
    if (!cands.length) { wrap.hidden = true; box.innerHTML = ''; return; }
    wrap.hidden = false;
    box.innerHTML = cands.map(function (c, i) {
      return '<button class="chip staff239-quickchip" type="button" data-staff239-quick="' + i + '" aria-label="' + esc(c.name) + ' 선택">' + esc(c.name) + (c.roleLabel ? ' · ' + esc(c.roleLabel) : '') + '</button>';
    }).join('');
  }
  function selectRole(role) {
    var r = ROLE_LIST.indexOf(role) !== -1 ? role : ROLE_LIST[0];
    addModal.role = r;
    var btns = D.querySelectorAll('#staff239Roles [data-staff239-role]');
    for (var i = 0; i < btns.length; i++) {
      var on = btns[i].getAttribute('data-staff239-role') === r;
      btns[i].classList.toggle('is-on', on);
      btns[i].setAttribute('aria-checked', on ? 'true' : 'false');
    }
  }
  function openAdd() {
    if (!isOwnerViewer()) { toastMsg('스태프 추가는 대표(오너)만 할 수 있어요.'); return false; }
    if (!state.loaded && state.error) { toastMsg(errText(state.error)); return false; }
    var m = $('staff239Modal'); if (!m) return false;
    addModal.open = true; addModal.prevFocus = D.activeElement || null; state.busy = false;
    var demo = state.source === 'demo';
    var db = $('staff239ModalDemoBadge'); if (db) db.hidden = !demo;
    var nEl = $('staff239Name'); if (nEl) nEl.value = '';
    var pEl = $('staff239Phone'); if (pEl) pEl.value = '';
    selectRole(ROLE_LIST[0]);
    setAddErr('');
    renderQuick();
    syncAddSubmit();
    m.hidden = false;
    try { D.documentElement.classList.add('staff239-lock'); } catch (eL) {}
    try { if (nEl) nEl.focus(); } catch (eF) {}
    return true;
  }
  function closeAdd() {
    var m = $('staff239Modal'); if (m) m.hidden = true;
    addModal.open = false; state.busy = false;
    try { D.documentElement.classList.remove('staff239-lock'); } catch (eL) {}
    var prev = addModal.prevFocus; addModal.prevFocus = null;
    try { if (prev && prev.focus && D.contains(prev)) prev.focus(); } catch (eF) {}
  }
  function confirmAdd() {
    if (state.busy || !addModal.open) return;
    var name = String(($('staff239Name') || {}).value || '').trim();
    var phone = normPhone(($('staff239Phone') || {}).value || '');
    if (name.length < 2) { setAddErr(errText('name_required')); return; }
    if (phone.length < 10 || phone.length > 11) { setAddErr(errText('invalid_phone')); return; }
    var roleLabel = addModal.role || ROLE_LIST[0];
    if (state.source === 'demo') {
      var masked = phone.slice(0, 3) + '-****-' + phone.slice(-4);
      if (state.staff.some(function (s) { return s && s.active && s.phoneMasked === masked; })) { setAddErr(errText('already_staff')); return; }
      state.staff.push({ id: 'ST' + Date.now(), name: name, phoneMasked: masked, roleLabel: roleLabel, active: true, addedAt: new Date().toISOString(), owner: false });
      state.summary = { ownerCount: 1, staffCount: activeStaff().length };
      closeAdd();
      render();
      toastMsg('시연 모드예요. 실제 권한은 바뀌지 않아요.');
      return;
    }
    var tok = adminToken();
    if (!tok) { setAddErr(errText('admin_required')); return; }
    setAddErr('');
    state.busy = true; syncAddSubmit();
    var p;
    try {
      p = W.fetch(API + '/api/admin/staff', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Admin-Token': tok },
        body: JSON.stringify({ name: name, phone: phone, roleLabel: roleLabel }),
        cache: 'no-store', credentials: 'omit'
      });
    } catch (e0) { p = Promise.reject(e0); }
    p.then(function (r) {
      return r.text().then(function (t) { var d = null; try { d = t ? JSON.parse(t) : null; } catch (e) {} return { status: r.status, body: d || {} }; });
    }).then(function (x) {
      state.busy = false;
      if (x.status === 200 && x.body && x.body.ok === true) {
        closeAdd();
        toastMsg('스태프를 추가했어요 · ' + name + ' · ' + roleLabel);
        load();
        return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      setAddErr(errText(code));
      syncAddSubmit();
    }).catch(function () {
      state.busy = false;
      setAddErr(errText('network'));
      syncAddSubmit();
    });
  }

  /* ---------- 해제 확인 모달 ---------- */
  function setRmErr(msg) {
    var el = $('staff239RmErr');
    if (!el) return;
    if (!msg) { el.hidden = true; el.textContent = ''; return; }
    el.textContent = String(msg); el.hidden = false;
  }
  function openRemove(id) {
    var hit = null;
    (state.staff || []).forEach(function (s) { if (s && String(s.id || '') === String(id)) hit = s; });
    if (!hit) { toastMsg(errText('staff_not_found')); return false; }
    if (hit.owner) { toastMsg(errText('cannot_remove_owner')); return false; }
    if (!isOwnerViewer()) { toastMsg(errText('owner_required')); return false; }
    var m = $('staff239RemoveModal'); if (!m) return false;
    rmModal.open = true; rmModal.id = String(id); rmModal.name = hit.name || '';
    rmModal.prevFocus = D.activeElement || null; state.busy = false;
    var demo = state.source === 'demo';
    var db = $('staff239RemoveDemoBadge'); if (db) db.hidden = !demo;
    var t = function (gid, v) { var el = $(gid); if (el) el.textContent = String(v == null ? '' : v); };
    t('staff239RmName', hit.name || '');
    t('staff239RmPhone', hit.phoneMasked || '');
    t('staff239RmRole', hit.roleLabel || '');
    var warn = $('staff239RmWarn');
    if (warn) warn.textContent = demo
      ? '시연 화면이에요. 확인을 눌러도 실제 권한은 바뀌지 않아요.'
      : '해제하면 이 번호로 로그인해도 관리자 화면이 열리지 않아요. 서버 관리자 토큰도 바로 무효가 돼요.';
    var btn = $('staff239RmConfirm');
    if (btn) { btn.disabled = false; btn.textContent = demo ? '예시로 해제' : '권한 해제'; btn.setAttribute('aria-busy', 'false'); }
    setRmErr('');
    m.hidden = false;
    try { D.documentElement.classList.add('staff239-lock'); } catch (eL) {}
    try { if (btn) btn.focus(); } catch (eF) {}
    return true;
  }
  function closeRemove() {
    var m = $('staff239RemoveModal'); if (m) m.hidden = true;
    rmModal.open = false; state.busy = false;
    try { D.documentElement.classList.remove('staff239-lock'); } catch (eL) {}
    var prev = rmModal.prevFocus; rmModal.prevFocus = null;
    try { if (prev && prev.focus && D.contains(prev)) prev.focus(); } catch (eF) {}
  }
  function confirmRemove() {
    if (state.busy || !rmModal.open) return;
    var id = rmModal.id;
    if (state.source === 'demo') {
      (state.staff || []).forEach(function (s) { if (s && String(s.id || '') === id) { s.active = false; s.revokedAt = new Date().toISOString(); } });
      state.summary = { ownerCount: 1, staffCount: activeStaff().length };
      closeRemove();
      render();
      toastMsg('시연 모드예요. 실제 권한은 바뀌지 않아요.');
      return;
    }
    var tok = adminToken();
    if (!tok) { setRmErr(errText('admin_required')); return; }
    setRmErr('');
    state.busy = true;
    var btn = $('staff239RmConfirm');
    if (btn) { btn.disabled = true; btn.textContent = '해제 중…'; btn.setAttribute('aria-busy', 'true'); }
    var p;
    try {
      p = W.fetch(API + '/api/admin/staff', {
        method: 'DELETE',
        headers: { 'Content-Type': 'application/json', 'X-Admin-Token': tok },
        body: JSON.stringify({ id: id }),
        cache: 'no-store', credentials: 'omit'
      });
    } catch (e0) { p = Promise.reject(e0); }
    p.then(function (r) {
      return r.text().then(function (t) { var d = null; try { d = t ? JSON.parse(t) : null; } catch (e) {} return { status: r.status, body: d || {} }; });
    }).then(function (x) {
      state.busy = false;
      if (x.status === 200 && x.body && x.body.ok === true) {
        closeRemove();
        toastMsg('스태프 권한을 해제했어요 · ' + rmModal.name);
        state.staff = (state.staff || []).map(function (s) { if (s && String(s.id || '') === id) { var n = {}; for (var k in s) if (Object.prototype.hasOwnProperty.call(s, k)) n[k] = s[k]; n.active = false; return n; } return s; });
        state.summary = { ownerCount: 1, staffCount: activeStaff().length };
        render();
        load();
        return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      setRmErr(errText(code));
      if (btn) { btn.disabled = false; btn.textContent = state.source === 'demo' ? '예시로 해제' : '권한 해제'; btn.setAttribute('aria-busy', 'false'); }
    }).catch(function () {
      state.busy = false;
      setRmErr(errText('network'));
      if (btn) { btn.disabled = false; btn.textContent = '권한 해제'; btn.setAttribute('aria-busy', 'false'); }
    });
  }

  /* ---------- 표시 감지(상세 패널이 열렸을 때만 자동 불러오기) ---------- */
  function visibleNow() {
    if (isDemo()) return true;
    var sec = $('adminStaffSec239'); if (!sec) return false;
    if (sec.hasAttribute('hidden')) return false;
    if (sec.classList.contains('a104-hide') || sec.classList.contains('s88-off')) return false;
    var scr = $('screen-admin');
    if (!scr || !scr.classList.contains('is-active')) return false;
    if (!scr.classList.contains('adm104-open')) return false;
    return true;
  }
  function maybeAutoLoad() {
    try {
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
    if (t.closest('#staff239AddBtn')) { e.preventDefault(); openAdd(); return; }
    var rm = t.closest('[data-staff239-remove]');
    if (rm) { e.preventDefault(); openRemove(rm.getAttribute('data-staff239-remove')); return; }
    var roleBtn = t.closest('#staff239Roles [data-staff239-role]');
    if (roleBtn) { e.preventDefault(); selectRole(roleBtn.getAttribute('data-staff239-role')); return; }
    var qk = t.closest('#staff239Quick [data-staff239-quick]');
    if (qk) {
      e.preventDefault();
      var idx = Number(qk.getAttribute('data-staff239-quick'));
      var c = (state.candidates || [])[idx];
      if (c) {
        var nEl = $('staff239Name'), pEl = $('staff239Phone');
        if (nEl) nEl.value = c.name || '';
        if (pEl) pEl.value = fmtPhoneInput(c.phone || '');
        if (c.roleLabel && ROLE_LIST.indexOf(c.roleLabel) !== -1) selectRole(c.roleLabel);
        setAddErr(''); syncAddSubmit();
      }
      return;
    }
    if (t.closest('#staff239Submit')) { e.preventDefault(); confirmAdd(); return; }
    if (t.closest('#staff239RmConfirm')) { e.preventDefault(); confirmRemove(); return; }
    if (t.closest('[data-staff239-close]')) { if (state.busy) return; e.preventDefault(); closeAdd(); return; }
    if (t.closest('[data-staff239-rm-close]')) { if (state.busy) return; e.preventDefault(); closeRemove(); return; }
    if (t.closest('[data-a104-open="staff239"]')) { setTimeout(maybeAutoLoad, 80); return; }
  }
  function onDocInput(e) {
    if (!e.target) return;
    if (e.target.id === 'staff239Phone') {
      var el = e.target;
      var pos = el.selectionStart;
      var before = digits(el.value).length;
      el.value = fmtPhoneInput(el.value);
      try { if (pos != null && before <= digits(el.value).length) el.setSelectionRange(el.value.length, el.value.length); } catch (eP) {}
      setAddErr(''); syncAddSubmit(); return;
    }
    if (e.target.id === 'staff239Name') { setAddErr(''); syncAddSubmit(); }
  }
  function onKeyDown(e) {
    if (e.key !== 'Escape' && e.key !== 'Esc') return;
    if (addModal.open) { if (state.busy) return; e.preventDefault(); closeAdd(); return; }
    if (rmModal.open) { if (state.busy) return; e.preventDefault(); closeRemove(); }
  }

  function init() {
    if (!$('adminStaffSec239')) return;
    D.addEventListener('click', onDocClick, true);
    D.addEventListener('input', onDocInput, true);
    D.addEventListener('keydown', onKeyDown, true);
    if (isDemo()) {
      state.source = 'demo'; state.owner = demoOwner(); state.staff = demoStaff(); state.candidates = demoCandidates();
      state.viewer = { owner: true }; state.summary = { ownerCount: 1, staffCount: activeStaff().length };
      state.loaded = true; render();
    } else {
      render();
      try {
        if (W.MutationObserver) {
          var mo = new W.MutationObserver(scheduleCheck);
          var a = $('adminSeg88'); if (a) mo.observe(a, { attributes: true, attributeFilter: ['data-s88-tab', 'class'] });
          var sec = $('adminStaffSec239'); if (sec) mo.observe(sec, { attributes: true, attributeFilter: ['class', 'hidden'] });
          var sc = $('screen-admin'); if (sc) mo.observe(sc, { attributes: true, attributeFilter: ['class'] });
          var host = $('a104First'); if (host) mo.observe(host, { childList: true, subtree: true });
        }
      } catch (eM) {}
      setTimeout(maybeAutoLoad, 400); setTimeout(maybeAutoLoad, 1200);
    }
  }

  try {
    W.__ttokttokStaff239 = {
      version: 'v239',
      state: function () { return { source: state.source, owner: state.owner, staff: (state.staff || []).slice(), summary: state.summary, viewer: state.viewer, loaded: state.loaded, loading: state.loading, error: state.error, busy: state.busy, addOpen: addModal.open, rmOpen: rmModal.open, candidates: (state.candidates || []).slice() }; },
      load: load, render: render, errText: errText, visibleNow: visibleNow, maybeAutoLoad: maybeAutoLoad,
      openAdd: openAdd, closeAdd: closeAdd, confirmAdd: confirmAdd, selectRole: selectRole,
      openRemove: openRemove, closeRemove: closeRemove, confirmRemove: confirmRemove,
      demoRows: demoStaff, adminToken: adminToken, ROLES: ROLE_LIST.slice(), applyCandidatesFromIntake: applyCandidatesFromIntake,
      _setStateForTest: function (patch) { if (patch && typeof patch === 'object') { for (var k in patch) if (Object.prototype.hasOwnProperty.call(patch, k)) state[k] = patch[k]; } }
    };
  } catch (eX) {}

  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', init);
  else init();
})();

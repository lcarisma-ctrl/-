/* 똑똑쌤 v234 — ops.html(선생님·운영 콘솔) · demo.html 공통 런타임 레이어
   1) ops.html 전용 진입 화면: 환자용 게이트/홈 대신 '선생님·운영 콘솔' 전용 진입(역할 전환 안내 포함)
   2) 가로 스크롤 레일(.rail88) 점 인디케이터
   3) 역할(선생님/운영) 전환 시 진입 화면 자동 정리 */
(function () {
  'use strict';
  var D = document, W = window;
  var root = D.documentElement;
  try { root.classList.add('ops234'); } catch (e) {}

  function isDemo() { return !!W.__TT_DEMO156__; }
  function isOps() { return !isDemo(); }
  function roleNow() {
    try { return (W.__ttokttokRole && W.__ttokttokRole.role) || ''; } catch (e) { return ''; }
  }
  function authorized() {
    var r = roleNow();
    if (r === 'therapist' || r === 'admin') return true;
    var b = D.body ? D.body.classList : null;
    if (b && (b.contains('mode-therapist') || b.contains('mode-admin'))) return true;
    return false;
  }

  /* ---------- 1) ops 전용 진입 화면 ---------- */
  function buildEntry() {
    if (D.getElementById('ops234Entry')) return D.getElementById('ops234Entry');
    var el = D.createElement('section');
    el.id = 'ops234Entry';
    el.setAttribute('aria-label', '똑똑쌤 선생님·운영 콘솔 진입');
    el.innerHTML = ''
      + '<div class="oe-wrap">'
      + '  <div class="oe-brand"><img src="assets/logo-180.png" alt="" width="32" height="32"><span>똑똑<em>쌤</em></span></div>'
      + '  <p class="oe-eyebrow">선생님 · 운영 콘솔</p>'
      + '  <h1>선생님과 운영팀을 위한 화면이에요</h1>'
      + '  <p class="oe-lead">환자·보호자는 똑똑쌤 앱을 이용해요. 선생님은 일정·환자·정산을, 운영팀은 배정·상담·정산을 여기서 처리해요.</p>'
      + '  <div class="oe-roles">'
      + '    <button class="oe-card" type="button" id="ops234Teacher" data-ops234-role="therapist">'
      + '      <span class="oe-ico" aria-hidden="true"><svg class="ic" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 10.5h15a1.5 1.5 0 0 1 1.5 1.5v7.5a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 19.5V12a1.5 1.5 0 0 1 1.5-1.5z"/><path d="M8 10.5V7a4 4 0 0 1 8 0v3.5"/><path d="M12 14.5v2.5"/></svg></span>'
      + '      <span class="oe-body"><b>선생님 로그인</b><small>오늘 방문 · 일정 · 환자 · 2분 일지 · 정산</small></span>'
      + '      <svg class="ic oe-chev" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 5.5 6.5 6.5L9 18.5"/></svg>'
      + '    </button>'
      + '    <button class="oe-card" type="button" id="ops234Admin" data-ops234-role="admin">'
      + '      <span class="oe-ico" aria-hidden="true"><svg class="ic" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.2 5 6v5.4c0 4.3 3 7.6 7 9.4 4-1.8 7-5.1 7-9.4V6z"/><path d="m9 12 2.2 2.2 3.9-4.2"/></svg></span>'
      + '      <span class="oe-body"><b>운영자 콘솔</b><small>오늘 · 배정 · 상담 · 정산 · 더보기</small></span>'
      + '      <svg class="ic oe-chev" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 5.5 6.5 6.5L9 18.5"/></svg>'
      + '    </button>'
      + '  </div>'
      + '  <p class="oe-note">로그인하면 상단의 <b>모드 전환</b> 버튼으로 선생님 화면과 운영 화면을 오갈 수 있어요. 환자 화면으로 가려면 아래 버튼을 눌러 주세요.</p>'
      + '  <a class="oe-patient" href="index.html">환자·보호자 앱(똑똑쌤) 열기</a>'
      + '  <p class="oe-foot"><b>똑똑쌤은 의료기관이 아니에요.</b> 선생님은 면허·경력 확인과 배상책임보험 가입(활동 시작 전 적용) 후 활동해요.</p>'
      + '</div>';
    D.body.appendChild(el);
    el.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-ops234-role]') : null;
      if (!b) return;
      var r = b.getAttribute('data-ops234-role');
      el.classList.remove('is-open');
      try {
        var legacy = D.getElementById(r === 'therapist' ? 'gateTeacherLogin144' : 'gateAdminLogin184');
        if (legacy) legacy.click();
      } catch (err) {}
    });
    return el;
  }

  function showEntry() {
    if (!isOps() || authorized()) return;
    var el = buildEntry();
    root.classList.add('ops234-locked');
    el.classList.add('is-open');
    try { el.removeAttribute('inert'); el.removeAttribute('aria-hidden'); } catch (e) {}
  }
  function hideEntry() {
    var el = D.getElementById('ops234Entry');
    if (el) el.classList.remove('is-open');
    root.classList.remove('ops234-locked');
  }

  function tick() {
    if (!isOps()) return;
    if (authorized()) {
      hideEntry();
      return;
    }
    var gate = D.getElementById('entryGate');
    var gateOpen = !!(gate && gate.classList.contains('is-open'));
    var sheet = D.getElementById('gateSheet');
    var sheetOpen = !!(sheet && sheet.classList.contains('is-open'));
    var el = D.getElementById('ops234Entry');
    if (el && el.classList.contains('is-open') && el.hasAttribute('inert')) { try { el.removeAttribute('inert'); el.removeAttribute('aria-hidden'); } catch (e3) {} }
    if (gateOpen && !sheetOpen) {
      if (!el || !el.classList.contains('is-open')) showEntry();
      else { try { el.removeAttribute('inert'); el.removeAttribute('aria-hidden'); } catch (e2) {} }
    } else if (sheetOpen) {
      if (el) el.classList.remove('is-open');
    }
  }

  /* 시트를 닫고 돌아오면 진입 화면을 다시 보여 준다 */
  D.addEventListener('click', function (e) {
    if (!isOps()) return;
    if (e.target && e.target.closest && (e.target.closest('[data-gate-close]') || e.target.id === 'gateSheet')) {
      setTimeout(tick, 60);
    }
  }, true);

  /* ---------- 2) 가로 스크롤 레일 점 인디케이터 ---------- */
  function refreshRails() {
    try {
      var rails = D.querySelectorAll('.rail88');
      for (var i = 0; i < rails.length; i++) {
        var r = rails[i];
        var vis = r.offsetParent !== null && r.getBoundingClientRect().width > 0;
        var old = r.nextElementSibling;
        if (old && old.classList && old.classList.contains('rail234-dots')) {
          if (!vis || r.scrollWidth <= r.clientWidth + 4) { old.remove(); continue; }
        }
        if (!vis || r.scrollWidth <= r.clientWidth + 4) continue;
        var pages = Math.max(2, Math.round(r.scrollWidth / r.clientWidth));
        var dots = old && old.classList && old.classList.contains('rail234-dots') ? old : null;
        if (!dots) {
          dots = D.createElement('div');
          dots.className = 'rail234-dots';
          dots.setAttribute('aria-hidden', 'true');
          r.parentNode.insertBefore(dots, r.nextSibling);
        }
        while (dots.children.length < pages) dots.appendChild(D.createElement('i'));
        while (dots.children.length > pages) dots.removeChild(dots.lastChild);
        var idx = Math.min(pages - 1, Math.round(r.scrollLeft / r.clientWidth));
        for (var k = 0; k < pages; k++) dots.children[k].classList.toggle('is-on', k === idx);
      }
    } catch (e) {}
  }
  D.addEventListener('scroll', function (e) {
    var t = e.target;
    if (t && t.classList && t.classList.contains('rail88')) refreshRails();
  }, true);
  D.addEventListener('click', function (e) {
    if (e.target && e.target.closest && e.target.closest('.tabbtn')) setTimeout(refreshRails, 380);
  }, true);

  /* ---------- 2b) 운영 콘솔 상단 1줄 KPI ---------- */
  function refreshAdminKpi() {
    try {
      var host = D.getElementById('a104First');
      if (!host) return;
      var cards = host.querySelectorAll('.a104-card');
      if (!cards.length) return;
      var line = D.getElementById('adminKpiLine234');
      if (!line) {
        line = D.createElement('div');
        line.id = 'adminKpiLine234';
        line.className = 'admin-kpi234';
        line.setAttribute('aria-label', '운영 요약');
        host.insertBefore(line, host.firstChild);
        host.classList.add('has-kpi234');
      }
      var sig = '';
      var items = [];
      for (var i = 0; i < cards.length; i++) {
        var c = cards[i];
        var tEl = c.querySelector('.a104-card-t b');
        var nEl = c.querySelector('.a104-card-n b');
        if (!tEl || !nEl) continue;
        var title = (tEl.textContent || '').replace(/\s+/g, ' ').trim();
        var num = (nEl.textContent || '').replace(/\s+/g, ' ').trim();
        items.push({ title: title, num: num, warn: c.classList.contains('is-warn') });
        sig += title + '|' + num + '|' + (c.classList.contains('is-warn') ? '1' : '0') + ';';
      }
      if (!items.length || line.getAttribute('data-sig234') === sig) return;
      line.setAttribute('data-sig234', sig);
      var html = '';
      for (var k = 0; k < items.length; k++) {
        html += '<span class="k234' + (items[k].warn ? ' is-warn' : '') + '">' + items[k].title + ' <b>' + items[k].num + '</b></span>';
      }
      line.innerHTML = html;
    } catch (e) {}
  }

  /* ---------- 3) 부팅 ---------- */
  function boot() {
    try {
      if (isOps()) tick();
      refreshRails();
      refreshAdminKpi();
      try {
        if (!W.__ops234KpiObs) {
          var hostK = D.getElementById('a104First');
          if (hostK && W.MutationObserver) {
            W.__ops234KpiObs = new MutationObserver(function () { setTimeout(refreshAdminKpi, 30); });
            W.__ops234KpiObs.observe(hostK, { childList: true, subtree: true });
          }
        }
      } catch (eK) {}
      setTimeout(refreshRails, 500);
      setTimeout(function () { if (isOps()) tick(); }, 900);
      setTimeout(function () { if (isOps()) tick(); }, 1800);
    } catch (e) {}
  }
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', boot);
  else boot();
  W.addEventListener('load', function () { setTimeout(boot, 200); });
  try {
    W.__ttokttokOps234 = { showEntry: showEntry, hideEntry: hideEntry, tick: tick, refreshRails: refreshRails, refreshAdminKpi: refreshAdminKpi };
  } catch (e) {}
})();

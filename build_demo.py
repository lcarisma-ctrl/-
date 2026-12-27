#!/usr/bin/env python3
"""v156 · 시연용 미리보기(demo.html) 생성기.

공개 ops.html(v158 선생님·관리자 앱)의 __TT_DEVTOOLS__ 보안 가드는 그대로 두고, 그 파일을 복사해
맨 앞에 시연 가드(결제·문자·알림톡·sslip.io 외부 전송 강제 차단 + 상단 배지 +
고객/선생님/관리자 바로 보기 스위치)를 끼워 넣은 별도 정적 파일을 만든다.

실행: python3 build_demo.py
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
src = (ROOT / "ops.html").read_text(encoding="utf-8")

BAR = '''<style id="demo156Style">
#demo156Bar{position:fixed;left:0;right:0;top:0;z-index:9999;display:flex;align-items:center;gap:4px 8px;padding:4px 8px;background:#14213D;color:#fff;font:700 11.5px/1.3 system-ui,-apple-system,"Apple SD Gothic Neo",sans-serif;flex-wrap:wrap}
#demo156Bar .dm156-badge{font-weight:800;letter-spacing:-.01em}
#demo156Bar .dm156-badge-mini{display:none;font-weight:800;letter-spacing:-.01em;white-space:nowrap}
/* v215 — 320px 좁은 폰: 시연 바를 한 줄로 고정(축약 문구 + 작은 버튼) */
@media(max-width:380px){#demo156Bar{flex-wrap:nowrap;gap:4px;padding:4px 7px}#demo156Bar .dm156-badge-full{display:none}#demo156Bar .dm156-badge-mini{display:inline}#demo156Bar .dm156-btns{gap:2px}#demo156Bar button{padding:4px 7px;min-height:30px;font-size:11px;white-space:nowrap}}
#demo156Bar .dm156-note{display:none;font-weight:500;opacity:.82;font-size:11px}
#demo156Bar .dm156-btns{margin-left:auto;display:flex;gap:3px;flex:0 0 auto}
#demo156Bar button{border:1px solid rgba(255,255,255,.35);background:rgba(255,255,255,.08);color:#fff;border-radius:999px;padding:4px 9px;min-height:30px;font-size:11.5px;font-weight:700;cursor:pointer}
#demo156Bar button.is-on{background:#3182F6;border-color:#3182F6}
@media(min-width:640px){#demo156Bar .dm156-note{display:inline}}
/* v201 — 시연 상단 바가 줄바꿈(좁은 화면·아주 크게)으로 높아져도 머리말·본문을 덮지 않게 실제 높이(--dm156-h)만큼 아래로 띄운다 */
body{padding-top:var(--dm156-h,54px)!important}
.app-header{top:calc(var(--dm156-h,54px) - 2px)!important}
html{scroll-padding-top:calc(var(--dm156-h,54px) + 80px)!important}
/* v206 — 시연 바가 있는 만큼 시트·모달을 바 아래에 띄운다(설정 모달 제목·닫기 버튼이 바에 가리지 않게) */
body .sheet-backdrop.is-open .sheet{max-height:calc(100dvh - var(--dm156-h,54px) - 14px)!important;bottom:0!important}
/* v206 — 토스트도 시연 바 아래에서 띄운다(시트·로그인 시트 열림 상태 포함) */
body.sheet-open .toast{top:calc(var(--dm156-h,54px) + 14px)!important}
body.auth64-open .toast{top:calc(var(--dm156-h,54px) + 14px)!important;bottom:auto!important}
body.bookflow101:not(.sheet-open) .toast{top:calc(var(--dm156-h,54px) + 12px)!important}
/* v206 — 시연 바 글자 크기도 3단계에 맞춰 소폭 연동(1.0 → 1.08 → 1.15) */
html[data-textsize="lg"] #demo156Bar{font-size:12.4px}
html[data-textsize="xl"] #demo156Bar{font-size:13.2px}
html[data-textsize="lg"] #demo156Bar button{font-size:12.4px}
html[data-textsize="xl"] #demo156Bar button{font-size:13.2px}
html[data-textsize="lg"] #demo156Bar .dm156-note{font-size:11.9px}
html[data-textsize="xl"] #demo156Bar .dm156-note{font-size:12.7px}
/* v206 — 관리자 상세 제목 바(a104-bar)는 시연 바 + 머리말 아래에 붙인다 · 스크롤 여백도 시연 바 포함 */
body .a104-bar{top:calc(var(--dm156-h,54px) - 2px + var(--hdr206,56px))!important}
html{scroll-padding-top:calc(var(--dm156-h,54px) + var(--hdr206,56px) + 76px)!important}
</style>
<div id="demo156Bar" role="region" aria-label="시연용 미리보기 안내">
  <span class="dm156-badge"><span class="dm156-badge-full">시연용 미리보기 · 실결제/실발송 차단</span><span class="dm156-badge-mini">시연 · 차단 모드</span></span>
  <span class="dm156-note">결제·문자·알림톡·외부 서버 전송이 모두 막혀 있어요</span>
  <span class="dm156-btns">
    <button type="button" data-dm156-role="customer">고객</button>
    <button type="button" data-dm156-role="therapist">선생님</button>
    <button type="button" data-dm156-role="admin">관리자</button>
  </span>
</div>
<script id="demo156Guard">
(function () {
  'use strict';
  window.__TT_DEVTOOLS__ = true;
  window.__TT_DEMO156__ = true;
  /* v209 — 데모 전용 '예시 시연' 라벨을 CSS 로 켜기 위한 표식 */
  try { document.documentElement.classList.add('is-demo156'); } catch (e) {}
  var INITIAL_HASH156 = String(location.hash || '');
  var W = window, blockedLog = [];
  function isExternal(u) {
    var s = String(u == null ? '' : u).trim();
    if (!s) return false;
    if (/^https?:\\/\\//i.test(s)) {
      try { return new URL(s, location.href).origin !== location.origin; } catch (e) { return true; }
    }
    if (/^\\/\\//.test(s)) return true;
    if (/\\.sslip\\.io/i.test(s)) return true;
    return false;
  }
  function block(url, kind) {
    blockedLog.push({ url: String(url || ''), kind: kind || '' });
    try { window.__demo156Blocked = blockedLog; } catch (e) {}
  }
  var origFetch = W.fetch;
  W.fetch = function (url, opts) {
    var m = String((opts && opts.method) || 'GET').toUpperCase();
    if (m !== 'GET' || isExternal(url)) {
      block(url, 'fetch:' + m);
      return Promise.reject(new Error('DEMO_BLOCKED: 실결제·실발송이 차단된 시연용 미리보기입니다.'));
    }
    return origFetch ? origFetch.apply(this, arguments) : Promise.reject(new Error('DEMO_BLOCKED'));
  };
  try {
    var origOpen = XMLHttpRequest.prototype.open;
    var origSend = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function (method, url) {
      this.__dm156Blocked = (String(method || 'GET').toUpperCase() !== 'GET') || isExternal(url);
      if (this.__dm156Blocked) block(url, 'xhr:' + method);
      return origOpen.apply(this, arguments);
    };
    XMLHttpRequest.prototype.send = function () {
      if (this.__dm156Blocked) {
        var self = this;
        setTimeout(function () {
          try {
            if (typeof self.onerror === 'function') self.onerror(new Event('error'));
            self.dispatchEvent(new Event('error'));
            self.dispatchEvent(new Event('loadend'));
          } catch (e) {}
        }, 0);
        return;
      }
      return origSend.apply(this, arguments);
    };
  } catch (e) {}
  try { if (navigator.sendBeacon) navigator.sendBeacon = function (url) { block(url, 'beacon'); return false; }; } catch (e) {}
  try { W.open = function (url) { if (url) block(url, 'window.open'); return null; }; } catch (e) {}
  function guardNode(n) {
    try {
      if (n && n.tagName === 'SCRIPT' && n.src && isExternal(n.src)) { block(n.src, 'script'); return true; }
    } catch (e) {}
    return false;
  }
  try {
    var origAppend = Node.prototype.appendChild;
    var origInsert = Node.prototype.insertBefore;
    Node.prototype.appendChild = function (n) { if (guardNode(n)) return n; return origAppend.apply(this, arguments); };
    Node.prototype.insertBefore = function (n, ref) { if (guardNode(n)) return n; return origInsert.apply(this, arguments); };
    var mo = new MutationObserver(function () {
      var ss = document.querySelectorAll('script[src]');
      for (var i = 0; i < ss.length; i++) if (isExternal(ss[i].src)) { block(ss[i].src, 'script-dom'); ss[i].remove(); }
    });
    mo.observe(document.documentElement, { childList: true, subtree: true });
  } catch (e) {}
  function closeAnyGate() {
    try {
      var g = document.getElementById('entryGate'); if (g) g.classList.remove('is-open');
      document.body.classList.remove('gate-open');
      var gs = document.getElementById('gateSheet'); if (gs) gs.classList.remove('is-open');
      var bar = document.getElementById('demo156Bar'); if (bar) { bar.removeAttribute('inert'); bar.removeAttribute('aria-hidden'); }
    } catch (e) {}
  }
  function applyRole(role) {
    role = role === 'admin' ? 'admin' : (role === 'teacher' || role === 'therapist') ? 'therapist' : (role === 'guest' ? 'guest' : 'customer');
    if (typeof window.__ttokttokSetRole !== 'function') return false;
    closeAnyGate();
    try { window.__ttokttokSetRole(role); } catch (e) {}
    closeAnyGate();
    var btns = document.querySelectorAll('#demo156Bar [data-dm156-role]');
    for (var i = 0; i < btns.length; i++) btns[i].classList.toggle('is-on', btns[i].getAttribute('data-dm156-role') === role);
    try { window.__demo156RoleNow = role; } catch (e) {}
    return true;
  }
  W.__demo156 = { applyRole: applyRole, blocked: blockedLog, isExternal: isExternal };
  function roleFromHash() {
    var h = String(location.hash || INITIAL_HASH156 || '').replace('#', '').toLowerCase();
    if (h === 'admin' || h === 'ops') return 'admin';
    if (h === 'teacher' || h === 'therapist' || h === 'tp') return 'therapist';
    return 'customer';
  }
  function bootRole() {
    if (!window.__ttokttokBooted) return false;
    if (typeof window.__ttokttokSetRole !== 'function') {
      try { var gb = document.querySelector('#entryGate [data-login="demo"]'); if (gb) gb.click(); } catch (e) {}
      return false;
    }
    return applyRole(roleFromHash());
  }
  var tries = 0;
  /* v169 · 시연 앱 홈 문구를 본 앱(v3)과 맞춘다 — 프로필 심사 중 · 40분 무료 평가 · 비의료 고지 */
  function patchCopy169() {
    try {
      var chip = document.querySelector('.d3-hero-chip');
      if (chip && chip.getAttribute('data-demo169') !== '1') { chip.setAttribute('data-demo169', '1'); chip.innerHTML = '<i aria-hidden="true"></i>프로필 심사 중 · 상담 가능'; }
      var micros = document.querySelectorAll('.d3-micro');
      for (var i = 0; i < micros.length; i++) {
        var m = micros[i];
        if (m.hasAttribute('data-demo169-notmed')) continue;
        if (m.getAttribute('data-demo169') !== '1') { m.setAttribute('data-demo169', '1'); m.textContent = '첫 방문 40분 무료 평가 · 방문 재활 60분 90,000원'; }
      }
      if (!document.querySelector('[data-demo169-notmed]')) {
        var host = document.querySelector('#homeSimple81 .d3-biz') || document.querySelector('#homeSimple81');
        if (host) {
          var p = document.createElement('p');
          p.className = 'd3-micro'; p.setAttribute('data-demo169-notmed', '1');
          p.textContent = '똑똑쌤은 의료기관이 아니며, 안내되는 영역은 의학적 진단이나 치료가 아닌 1:1 방문 재활 운동·일상 기능 관리입니다.';
          host.appendChild(p);
        }
      }
      var fine = document.querySelector('#screen-teachers .t94-fine');
      if (fine && fine.getAttribute('data-demo169') !== '1') { fine.setAttribute('data-demo169', '1'); fine.textContent = '* 지금은 프로필 심사 중인 선생님만 있어요. 상담 신청을 남기면 심사가 끝난 뒤 예약을 안내해 드려요.'; }
      var inst = document.getElementById('teacherInstant94');
      if (inst && inst.getAttribute('data-demo169') !== '1') {
        inst.setAttribute('data-demo169', '1');
        for (var k = 0; k < inst.childNodes.length; k++) {
          if (inst.childNodes[k].nodeType === 3 && /바로 예약/.test(inst.childNodes[k].nodeValue)) { inst.childNodes[k].nodeValue = inst.childNodes[k].nodeValue.replace('바로 예약', '상담 가능'); }
        }
      }
    } catch (e) {}
  }
  var timer = setInterval(function () {
    tries++;
    patchCopy169();
    if (bootRole()) clearInterval(timer);
    if (tries > 400) clearInterval(timer);
  }, 100);
  window.addEventListener('hashchange', function () { bootRole(); setTimeout(patchCopy169, 300); });
  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest ? e.target.closest('#demo156Bar [data-dm156-role]') : null;
    if (!b) return;
    applyRole(b.getAttribute('data-dm156-role'));
  });
  /* v201 — 상단 시연 바의 실제 높이를 --dm156-h 로 반영(줄바꿈·글자 크기 변경 때마다 다시) */
  function syncBarH156() {
    try {
      var b = document.getElementById('demo156Bar');
      if (!b) return;
      var h = Math.round(b.getBoundingClientRect().height);
      if (h > 0) document.documentElement.style.setProperty('--dm156-h', h + 'px');
    } catch (e) {}
  }
  try {
    syncBarH156();
    window.addEventListener('resize', syncBarH156);
    window.addEventListener('load', syncBarH156);
    window.addEventListener('orientationchange', syncBarH156);
    if (window.ResizeObserver) {
      var bar156 = document.getElementById('demo156Bar');
      if (bar156) new ResizeObserver(syncBarH156).observe(bar156);
    }
    setTimeout(syncBarH156, 300); setTimeout(syncBarH156, 1200);
    try { new MutationObserver(syncBarH156).observe(document.documentElement, { attributes: true, attributeFilter: ['data-textsize'] }); } catch (e2) {}
  } catch (e) {}
})();
</script>
'''

marker = "<body>"
i = src.find(marker)
if i == -1:
    raise SystemExit("body marker not found")
if "demo156Guard" in src:
    raise SystemExit("index.html already has demo guard — refusing")
out = src[: i + len(marker)] + "\n" + BAR + src[i + len(marker):]
(ROOT / "demo.html").write_text(out, encoding="utf-8")
print("built demo.html:", len(out), "chars /", len(out.encode("utf-8")), "bytes")

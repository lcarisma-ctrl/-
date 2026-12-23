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
#demo156Bar .dm156-note{display:none;font-weight:500;opacity:.82;font-size:11px}
#demo156Bar .dm156-btns{margin-left:auto;display:flex;gap:3px;flex:0 0 auto}
#demo156Bar button{border:1px solid rgba(255,255,255,.35);background:rgba(255,255,255,.08);color:#fff;border-radius:999px;padding:4px 9px;min-height:30px;font-size:11.5px;font-weight:700;cursor:pointer}
#demo156Bar button.is-on{background:#3182F6;border-color:#3182F6}
@media(min-width:640px){#demo156Bar .dm156-note{display:inline}}
body{padding-top:54px!important}
.app-header{top:52px!important}
@media(min-width:520px){body{padding-top:48px!important}}
</style>
<div id="demo156Bar" role="region" aria-label="시연용 미리보기 안내">
  <span class="dm156-badge">시연용 미리보기 · 실결제/실발송 차단</span>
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
  var timer = setInterval(function () {
    tries++;
    if (bootRole()) clearInterval(timer);
    if (tries > 400) clearInterval(timer);
  }, 100);
  window.addEventListener('hashchange', function () { bootRole(); });
  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest ? e.target.closest('#demo156Bar [data-dm156-role]') : null;
    if (!b) return;
    applyRole(b.getAttribute('data-dm156-role'));
  });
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

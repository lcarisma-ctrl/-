#!/usr/bin/env python3
"""v252 · 시연용 미리보기(demo.html) 생성기.

공개 운영 콘솔(ops.html · v252 v3 운영 콘솔)을 복사해, 맨 앞에 시연 가드
(window.__TT_DEMO156__ = true · 외부 서버 전송과 GET 이외 요청을 모두 차단)를 끼워 넣는다.

  · demo 모드에서 운영 콘솔은 관리자 OTP 게이트 없이 열리고, 예시 데이터(접수·결제·선생님·후기·포인트)만
    보여 준다. 실제 서버 호출 · 결제 · 문자 · 환불은 일어나지 않는다(ops-core.js isDemo 분기).
  · 실행: python3 build_demo.py  (build.py 뒤에 실행 — ops.html 을 읽는다)
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
src = (ROOT / "ops.html").read_text(encoding="utf-8")

GUARD = '''<script id="demo156Guard">
(function () {
  'use strict';
  window.__TT_DEMO156__ = true;
  try { document.documentElement.classList.add('is-demo156'); } catch (e) {}
  var W = window, blockedLog = [];
  function isExternal(u) {
    var s = String(u == null ? '' : u).trim();
    if (!s) return false;
    if (/^https?:\\/\\//i.test(s)) {
      try { return new URL(s, location.href).origin !== location.origin; } catch (e) { return true; }
    }
    if (/^\\.?\\.?\\/\\//.test(s)) return true;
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
      return Promise.reject(new Error('DEMO_BLOCKED: 시연용 미리보기에서는 실제 서버로 보내지 않아요.'));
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
})();
</script>
'''

anchor = "<body>"
i = src.find(anchor)
if i == -1:
    raise SystemExit("[build_demo] ops.html 에 <body> 가 없습니다.")
out = src[:i + len(anchor)] + "\n" + GUARD + src[i + len(anchor):]
if "__TT_DEMO156__" not in out:
    raise SystemExit("[build_demo] 시연 가드가 주입되지 않았습니다.")
(ROOT / "demo.html").write_text(out, encoding="utf-8")
print("built demo.html (v252 시연용 · ops.html + 시연 가드):", len(out), "chars")

#!/usr/bin/env python3
"""v117 캡처 — 회원 탈퇴 서버 연동(확인·문자 인증 시트) · 알림톡 7종(관리자) · 설정/약관 링크.
로컬 HTTP 서버(127.0.0.1:8766)로 앱을 서빙해 390px·1280px 실화면을 찍는다."""
import os
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/ttoktok-v117"
os.makedirs(OUT, exist_ok=True)
PORT = 8766
HOST = "http://127.0.0.1:%d" % PORT
DEMO = HOST + "/index.html?auth=demo&intro=0&skipTutorial=1"
REAL = HOST + "/index.html?intro=0&skipTutorial=1"

def serve():
    h = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv

STUB = r"""() => {
  function res(status, obj) { return Promise.resolve({ ok: status < 400, status, text: function () { return Promise.resolve(JSON.stringify(obj)); } }); }
  window.__calls117 = [];
  window.fetch = function (url, opts) {
    var u = String(url); window.__calls117.push({ url: u, body: opts && opts.body });
    if (u.indexOf('/api/otp/send') !== -1) return res(200, { ok: true, expires_in: 180, resend_in: 60 });
    if (u.indexOf('/api/otp/verify') !== -1) return res(200, { ok: true, verified: true, token: 'tok_new', expires_in: 1800 });
    if (u.indexOf('/api/account/delete') !== -1) return res(200, { ok: true, id: 'DL-CAP', total: 3, via: 'token' });
    return res(404, { ok: false, error: 'not_found' });
  };
}"""

SESSION = """(expired) => {
  const now = Math.floor(Date.now() / 1000);
  localStorage.setItem('other_site_key', 'keep');
  localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({
    token: expired ? 'tok_old' : 'tok_fresh', provider: 'otp', phone: '01012345678',
    user: { id: 'usr_otp_x', phone: '01012345678' },
    token_expires_at: now + (expired ? -10 : 1800), trust_until: now + 30 * 86400,
    saved_at: new Date().toISOString()
  }));
}"""


def measure(pg):
    return pg.evaluate("() => Math.round(document.documentElement.scrollWidth - window.innerWidth)")


def run(b, W, H, mob, tag, fn):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                        is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    fn(page)
    page.wait_for_timeout(300)
    page.screenshot(path="%s/%s.png" % (OUT, tag))
    print(tag, "overflow", measure(page), "errs", errs[:1])
    ctx.close()


def boot(pg, url):
    pg.goto(url)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    pg.wait_for_timeout(420)


def demo_settings(pg):
    boot(pg, DEMO)
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(420)
    pg.eval_on_selector("#mpSettings", "el => el.click()")
    pg.wait_for_timeout(420)
    pg.evaluate("() => { const n = document.getElementById('setAcctNote98'); if (n) n.scrollIntoView({block:'center'}); }")
    pg.wait_for_timeout(260)


def demo_confirm(pg):
    demo_settings(pg)
    pg.eval_on_selector("#setLeave98", "el => el.click()")
    pg.wait_for_timeout(380)


def demo_faq_privacy(pg):
    boot(pg, DEMO)
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(420)
    pg.eval_on_selector("#mpSettings", "el => el.click()")
    pg.wait_for_timeout(360)
    pg.eval_on_selector('#settingsSheet [data-set-open="#mpFaqRow"]', "el => el.click()")
    pg.wait_for_timeout(420)
    pg.evaluate("() => { const b = document.querySelector('#faqTabs [data-terms=\"privacy\"]'); if (b) b.click(); }")
    pg.wait_for_timeout(300)
    pg.evaluate("() => { const b = document.getElementById('termsBody'); if (b) b.scrollIntoView({block:'start'}); }")
    pg.wait_for_timeout(260)


def demo_admin_talk(pg):
    boot(pg, DEMO)
    pg.eval_on_selector('[data-login="admin"]', "el => el.click()")
    pg.wait_for_timeout(420)
    pg.evaluate("() => { const a = window.__ttokttokAdm104Api; if (a) { a.tab('tools'); a.open('talk-alert'); } }")
    pg.wait_for_timeout(520)
    pg.evaluate("() => { const h = document.getElementById('sms104Alimtalk'); if (h) h.scrollIntoView({block:'center'}); }")
    pg.wait_for_timeout(260)


def real_leave(expired):
    def fn(pg):
        boot(pg, REAL)
        pg.evaluate(SESSION, expired)
        pg.reload()
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        pg.wait_for_timeout(420)
        pg.eval_on_selector("#mpSettings", "el => el.click()")
        pg.wait_for_timeout(420)
        pg.evaluate(STUB)
        pg.eval_on_selector("#setLeave98", "el => el.click()")
        pg.wait_for_timeout(360)
        pg.eval_on_selector("#confirmOk98", "el => el.click()")
        pg.wait_for_timeout(420)
        if expired:
            pg.eval_on_selector("#leaveSend117", "el => el.click()")
            pg.wait_for_timeout(420)
            pg.fill("#leaveCode117", "123456")
            pg.wait_for_timeout(220)
    return fn


if __name__ == "__main__":
    srv = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
            run(b, 390, 844, True, "v117-390-settings-account", demo_settings)
            run(b, 390, 844, True, "v117-390-leave-confirm", demo_confirm)
            run(b, 390, 844, True, "v117-390-faq-privacy", demo_faq_privacy)
            run(b, 390, 844, True, "v117-390-leave-token", real_leave(False))
            run(b, 390, 844, True, "v117-390-leave-otp", real_leave(True))
            run(b, 1280, 900, False, "v117-1280-leave-otp", real_leave(True))
            run(b, 390, 844, True, "v117-390-admin-alimtalk", demo_admin_talk)
            run(b, 1280, 900, False, "v117-1280-admin-alimtalk", demo_admin_talk)
            b.close()
    finally:
        srv.shutdown()
    print("captures ->", OUT)

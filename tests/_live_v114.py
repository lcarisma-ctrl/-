#!/usr/bin/env python3
"""v114 라이브 스모크 — 실제 배포본(?v=114)에서 로그인·인증 화면을 열어 확인한다."""
import json, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

URL = "https://lcarisma-ctrl.github.io/-/?v=114&intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttokttok-v114"


def mock(page):
    def handler(route):
        u = route.request.url
        if "/api/otp/send" in u:
            return route.fulfill(status=200, body=json.dumps({"ok": True, "expires_in": 180, "resend_in": 60}),
                                 headers={"content-type": "application/json"})
        if "/api/otp/verify" in u:
            return route.fulfill(status=200, body=json.dumps({"ok": True, "verified": True, "token": "a.b.c", "expires_in": 1800}),
                                 headers={"content-type": "application/json"})
        return route.continue_()
    page.route("**/api/otp/**", handler)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    mock(page)
    page.goto(URL, wait_until="load")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
    page.wait_for_timeout(500)
    ver = page.evaluate("() => (document.querySelector('meta[name=app-version]')||{}).content")
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(700)
    page.screenshot(path=f"{OUT}/live-390-01-phone.png")
    page.fill("#suPhone", "010-3348-8577")
    page.eval_on_selector("#suSend", "el => el.click()")
    page.wait_for_timeout(900)
    g = page.evaluate("""() => { const r=(s)=>{const e=document.querySelector(s); if(!e) return null; const b=e.getBoundingClientRect();
        return {t:Math.round(b.top),b:Math.round(b.bottom),h:Math.round(b.height),w:Math.round(b.width)};};
      return {prog:r('.auth64-prog'), title:(document.querySelector('#suT2')||{}).textContent,
              lead:(document.querySelector('#suCodeLead')||{}).textContent, cta:r('#suVerify'),
              links:[...document.querySelectorAll('.su-links .su-link')].map(x=>x.textContent),
              timer:(document.querySelector('#suTimer')||{}).textContent,
              ctaBg:getComputedStyle(document.querySelector('#suVerify')).backgroundColor,
              docW:document.documentElement.scrollWidth};}""")
    page.screenshot(path=f"{OUT}/live-390-02-otp.png")
    for ch in "839620":
        page.keyboard.type(ch, delay=30)
        page.wait_for_timeout(40)
    page.wait_for_timeout(250)
    live_cta = page.evaluate("() => getComputedStyle(document.querySelector('#suVerify')).backgroundColor")
    disabled = page.evaluate("() => document.querySelector('#suVerify').disabled")
    page.screenshot(path=f"{OUT}/live-390-03-otp-filled.png")
    print(json.dumps({"meta": ver, "geom": g, "filledCtaBg": live_cta, "verifyDisabled": disabled, "errors": errs[:3]},
                     ensure_ascii=False))
    ctx.close()
    b.close()

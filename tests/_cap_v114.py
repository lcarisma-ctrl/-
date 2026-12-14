#!/usr/bin/env python3
"""v114 로그인·인증 화면 캡처 — 390·1280·320·가로(667×375) × 1·2·3단계 + 로그인 진입."""
import json, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttokttok-v114"
os.makedirs(OUT, exist_ok=True)


def mock(page):
    def handler(route):
        u = route.request.url
        if "/api/otp/send" in u:
            return route.fulfill(status=200, body=json.dumps({"ok": True, "expires_in": 180, "resend_in": 60}),
                                 headers={"content-type": "application/json"})
        if "/api/otp/verify" in u:
            return route.fulfill(status=200, body=json.dumps({"ok": True, "verified": True, "token": "a.b.c", "expires_in": 1800}),
                                 headers={"content-type": "application/json"})
        return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
    page.route("**/api/otp/**", handler)


def run(b, W, H, mob, tag, scale="md"):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                        is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');}catch(e){}" % scale)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    mock(page)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(400)
    # 1단계 — 예약 흐름으로 열면 진행 바가 보인다
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(700)
    page.screenshot(path=f"{OUT}/{tag}-01-phone.png")
    page.fill("#suPhone", "010-3348-8577")
    page.eval_on_selector("#suSend", "el => el.click()")
    page.wait_for_timeout(800)
    page.screenshot(path=f"{OUT}/{tag}-02-otp.png")
    for ch in "839620":
        page.keyboard.type(ch, delay=30)
        page.wait_for_timeout(50)
    page.wait_for_timeout(250)
    page.screenshot(path=f"{OUT}/{tag}-03-otp-filled.png")
    page.eval_on_selector("#suVerify", "el => el.click()")
    page.wait_for_timeout(1100)
    page.screenshot(path=f"{OUT}/{tag}-04-name.png")
    # 로그인 진입(한 화면) — 진행 바·단계 표시가 없는 변형
    page.reload()
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(400)
    page.eval_on_selector("#gateSignupLink", "el => el.click()")
    page.wait_for_timeout(700)
    page.screenshot(path=f"{OUT}/{tag}-05-login.png")
    print(tag, "errors:", errs[:2])
    ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    run(b, 390, 844, True, "390")
    run(b, 390, 844, True, "390xl", "xl")
    run(b, 1280, 900, False, "1280")
    run(b, 320, 568, True, "320")
    run(b, 667, 375, True, "667-land")
    b.close()

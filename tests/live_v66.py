#!/usr/bin/env python3
"""v66 · 라이브(https://lcarisma-ctrl.github.io/-/?v=66) 실브라우저 확인.

로컬 빌드가 아니라 **배포된 주소**에서 6칸 입력·아주 크게 첫 화면·가로 토스트 띠를 확인한다.
실제 문자는 보내지 않는다(auth 호출을 mock).
실행: python3 tests/live_v66.py
"""
import base64
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "https://lcarisma-ctrl.github.io/-/?v=66&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview")
ok_count = 0
bad = []


def ok(name, cond, detail=""):
    global ok_count
    if cond:
        ok_count += 1
        print("  ✓", name)
    else:
        bad.append(name + (" :: " + str(detail) if detail else ""))
        print("  ✗", name, detail)


def b64(o):
    return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")


TOKEN = b64({"alg": "HS256"}) + "." + b64({"sub": "u-1", "phone": "+821099998888"}) + ".sig"


def mock(pg):
    def h(route):
        u = route.request.url
        if "/auth/v1/otp" in u:
            return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
        if "/auth/v1/verify" in u:
            return route.fulfill(status=200, headers={"content-type": "application/json"},
                                 body=json.dumps({"access_token": TOKEN, "refresh_token": "r", "expires_in": 3600,
                                                  "user": {"id": "u-1", "phone": "+821099998888"}}))
        return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
    pg.route("**/auth/v1/**", h)
    pg.route("**/rest/v1/**", h)


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])

        def ctx_for(w, h, scale="md", theme="light"):
            mob = w <= 500
            c = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                               is_mobile=mob, has_touch=mob, locale="ko-KR")
            c.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');"
                              "localStorage.setItem('ttokttok_textsize_v1','%s');"
                              "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            return c

        # 390 — 버전·부팅·6칸 입력·붙여넣기
        c = ctx_for(390, 844)
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        mock(pg)
        pg.goto(URL, wait_until="domcontentloaded")
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        pg.wait_for_timeout(300)
        ok("라이브 v66 — app-version", pg.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v66")
        ok("라이브 v66 — 부팅", True)
        pg.eval_on_selector("#gateSignupLink", "el => el.click()")
        pg.wait_for_timeout(400)
        pg.fill("#suPhone", "010-9999-8888")
        pg.eval_on_selector("#suSend", "el => el.click()")
        pg.wait_for_timeout(900)
        pg.click('[data-su-digit="1"]')
        pg.keyboard.type("135790", delay=45)
        pg.wait_for_timeout(200)
        st = pg.evaluate("() => window.__ttokttokOtp66.state()")
        ok("라이브 — 한 자리씩 6자리 완성·버튼 활성", st["value"] == "135790" and st["verifyDisabled"] is False, st)
        pg.keyboard.press("Backspace")
        pg.keyboard.press("Backspace")
        pg.wait_for_timeout(120)
        st = pg.evaluate("() => window.__ttokttokOtp66.state()")
        ok("라이브 — Backspace 두 번이면 4자리", st["value"] == "1357" and st["verifyDisabled"] is True, st)
        pg.evaluate("""() => {
          const dt = new DataTransfer(); dt.setData('text/plain', '241 315');
          document.querySelector('#signupFlow [data-su-digit="2"]')
            .dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
        }""")
        pg.wait_for_timeout(150)
        st = pg.evaluate("() => window.__ttokttokOtp66.state()")
        ok("라이브 — 붙여넣기 6자리", st["value"] == "241315" and st["complete"] is True, st)
        pg.screenshot(path=os.path.join(SHOT, "live_v66_otp_390.png"))
        ok("라이브 — JS 오류 0", not errs, errs[:2])
        c.close()

        # 320 + 아주 크게 — 6칸이 다 들어온다
        c = ctx_for(320, 568, "xl")
        pg = c.new_page()
        mock(pg)
        pg.goto(URL, wait_until="domcontentloaded")
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        pg.wait_for_timeout(300)
        g = pg.evaluate("""() => { const g = document.getElementById('entryGate');
          return {sh: g.scrollHeight, ch: g.clientHeight,
                  cta2: Math.round(document.getElementById('gateCall').getBoundingClientRect().bottom),
                  docW: document.documentElement.scrollWidth}; }""")
        ok("라이브 320 아주 크게 — 두 버튼까지 화면 안", g["cta2"] <= 568, g)
        ok("라이브 320 아주 크게 — 가로 넘침 0", g["docW"] <= 321, g["docW"])
        pg.eval_on_selector("#gateSignupLink", "el => el.click()")
        pg.wait_for_timeout(400)
        pg.fill("#suPhone", "010-9999-8888")
        pg.eval_on_selector("#suSend", "el => el.click()")
        pg.wait_for_timeout(900)
        cells = pg.evaluate("""() => [...document.querySelectorAll('#signupFlow [data-su-digit]')].map(c => {
          const b = c.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width)}; })""")
        ok("라이브 320 아주 크게 — 6칸 모두 화면 안", len(cells) == 6 and cells[-1]["r"] <= 321 and cells[0]["l"] >= 0, cells)
        ok("라이브 320 아주 크게 — 칸 폭 36px 이상", all(x["w"] >= 36 for x in cells), [x["w"] for x in cells])
        pg.screenshot(path=os.path.join(SHOT, "live_v66_otp_320xl.png"))
        c.close()

        # 667 가로 — 토스트가 제목을 덮지 않는다
        c = ctx_for(667, 375)
        pg = c.new_page()
        mock(pg)
        pg.goto(URL, wait_until="domcontentloaded")
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        pg.wait_for_timeout(250)
        pg.eval_on_selector("#gateSignupLink", "el => el.click()")
        pg.wait_for_timeout(380)
        pg.fill("#suPhone", "010-9999-8888")
        pg.eval_on_selector("#suSend", "el => el.click()")
        pg.wait_for_timeout(800)
        g = pg.evaluate("""() => { const t = document.getElementById('toast').getBoundingClientRect();
          const ti = document.querySelector('#signupFlow .su:not([hidden]) .su-title').getBoundingClientRect();
          const cta = document.querySelector('#signupFlow .su:not([hidden]) .su-cta').getBoundingClientRect();
          return {toastB: Math.round(t.bottom), titleT: Math.round(ti.top), ctaB: Math.round(cta.bottom),
                  on: document.getElementById('toast').classList.contains('is-on')}; }""")
        ok("라이브 667 가로 — 토스트가 제목·버튼을 덮지 않는다",
           (not g["on"]) or (g["toastB"] <= g["titleT"] + 1), g)
        ok("라이브 667 가로 — 2단계 주 버튼이 화면 안", g["ctaB"] <= 375, g)
        pg.screenshot(path=os.path.join(SHOT, "live_v66_login2_667.png"))
        c.close()
        br.close()

    print("\nRESULT: %d passed, %d failed" % (ok_count, len(bad)))
    if bad:
        print("FAILURES:")
        for b in bad:
            print(" -", b)
        sys.exit(1)


if __name__ == "__main__":
    main()

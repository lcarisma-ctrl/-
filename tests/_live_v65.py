#!/usr/bin/env python3
"""v65 · 라이브(https://lcarisma-ctrl.github.io/-/) 확인 — 스켈레톤·로그인 토스트·문구.

문자는 한 건도 보내지 않는다(/auth/v1/** 응답은 mock).
실행: python3 tests/_live_v65.py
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

URL = "https://lcarisma-ctrl.github.io/-/?v=65&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview")
ok_n, bad = 0, []


def ok(name, cond, detail=""):
    global ok_n
    if cond:
        ok_n += 1
        print("  ✓", name)
    else:
        bad.append(name + (" :: " + str(detail) if detail else ""))
        print("  ✗", name, detail)


def b64(o):
    return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")


TOKEN = b64({"alg": "HS256"}) + "." + b64({"sub": "u-1", "phone": "+821099998888"}) + ".sig"


def mock(pg):
    def handler(route):
        u = route.request.url
        if "/auth/v1/otp" in u:
            return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
        if "/auth/v1/verify" in u:
            return route.fulfill(status=200, headers={"content-type": "application/json"},
                                 body=json.dumps({"access_token": TOKEN, "refresh_token": "r", "expires_in": 3600,
                                                  "user": {"id": "u-1", "phone": "+821099998888"}}))
        return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
    pg.route("**/auth/v1/**", handler)
    pg.route("**/rest/v1/**", handler)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        # 1) 버전·부팅
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1')}catch(e){}")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        mock(page)
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        page.wait_for_timeout(300)
        ok("meta app-version v65", page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v65",
           page.evaluate("() => document.querySelector('meta[name=app-version]').content"))
        ok("부팅 오류 0", not errs, errs[:2])

        # 2) 로그인 2단계 토스트 자리
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(420)
        page.fill("#suPhone", "010-9999-8888")
        page.eval_on_selector("#suSend", "el => el.click()")
        page.wait_for_timeout(700)
        g = page.evaluate("""() => {
          const r = (s) => { const el = document.querySelector(s); if (!el) return null;
            const b = el.getBoundingClientRect(); return {t: Math.round(b.top), b: Math.round(b.bottom)}; };
          const back = document.getElementById('suBack'); const bb = back.getBoundingClientRect();
          const hit = document.elementFromPoint(bb.left + bb.width / 2, bb.top + bb.height / 2);
          return {head: r('#gateSheet .auth64-head'), toast: r('#toast'), cta: r('#signupFlow .su:not([hidden]) .su-cta'),
            on: document.getElementById('toast').classList.contains('is-on'),
            auth64: document.body.classList.contains('auth64-open'),
            backHit: !!(hit && (hit === back || back.contains(hit)))}; }""")
        ok("인증번호 토스트가 떠 있다", g["on"] and g["toast"], g)
        ok("토스트가 머리말을 덮지 않는다", g["toast"]["t"] >= g["head"]["b"], [g["head"], g["toast"]])
        ok("뒤로가기가 눌리는 자리", g["backHit"] is True, g)
        ok("토스트가 주 버튼을 덮지 않는다", g["toast"]["t"] >= g["cta"]["b"], [g["cta"], g["toast"]])
        ok("body.auth64-open", g["auth64"] is True)
        page.screenshot(path=os.path.join(SHOT, "v65_live_login2_390.png"))
        ctx.close()

        # 3) 스켈레톤(라이브) — 375 처음 켠 순간
        ctx = b.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');"
                            "localStorage.setItem('ttokttok_skel_v1','1');}catch(e){}")
        page = ctx.new_page()
        mock(page)
        page.goto(URL + "&skelms=3000")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        page.wait_for_timeout(200)
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(300)
        page.eval_on_selector('#gateSheet [data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(3200)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(250)
        sk = page.evaluate("""() => { const l = document.getElementById('teacherList');
          return {n: document.querySelectorAll('#teacherList .teacher.is-skel').length,
                  h: Math.round(l.getBoundingClientRect().height), v: l.style.getPropertyValue('--tt-skel-h')}; }""")
        page.evaluate("""() => { const l = document.getElementById('teacherList');
          window.scrollTo(0, l.getBoundingClientRect().top + window.scrollY - 100); }""")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(SHOT, "v65_live_skel_375.png"))
        page.wait_for_timeout(3400)
        real = page.evaluate("() => Math.round(document.getElementById('teacherList').getBoundingClientRect().height)")
        ok("라이브 스켈레톤 8장·예약 높이", sk["n"] == 8 and sk["v"].endswith("px"), sk)
        ok("라이브 스켈레톤↔실제 6px 이내", abs(real - sk["h"]) <= 6, [sk["h"], real])
        why = page.inner_text("#whyPickCard")
        ok("근거 카드 '평점' 표기", "평점 4.9" in why and "후기 128개" in why, why[:80])
        ctx.close()
        b.close()

    print("\nRESULT: %d passed, %d failed" % (ok_n, len(bad)))
    if bad:
        print("FAILURES:")
        for x in bad:
            print(" -", x)
        sys.exit(1)


if __name__ == "__main__":
    main()

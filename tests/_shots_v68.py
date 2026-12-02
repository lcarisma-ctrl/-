#!/usr/bin/env python3
"""v68 · 애플·토스 스타일 전면 리디자인 — 대표 화면 스크린샷.

첫 화면(게이트) · 둘러보기 홈 · 선생님 · 예약 · 일지 · 내 정보 · 로그인 1/2/3단계를
320×568 · 390×844 · 1280×900 × 라이트/다크로 찍는다.

실행: python3 tests/_shots_v68.py [--only gate,guest,...]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview")
ONLY = set()
for a in sys.argv[1:]:
    if a.startswith("--only="):
        ONLY = set(a.split("=", 1)[1].split(","))


def want(name):
    return not ONLY or name in ONLY


def ctx_for(b, w, h, theme, ts):
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                        is_mobile=(w < 700), has_touch=(w < 700), locale="ko-KR")
    ctx.add_init_script(
        "try{localStorage.setItem('ttokttok_theme_v1','%s');"
        "localStorage.setItem('ttokttok_textsize_v1','%s');"
        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, ts))
    return ctx


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(220)


VIEWS = ((390, 844, True), (320, 568, True), (1280, 900, False))


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h, mob) in VIEWS:
            for theme in ("light", "dark"):
                tag = "%d_%s" % (w, theme)
                ctx = ctx_for(b, w, h, theme, "md")
                page = ctx.new_page()

                if want("gate"):
                    boot(page)
                    page.wait_for_timeout(300)
                    page.screenshot(path=os.path.join(SHOT, "v68_gate_%s.png" % tag))

                if want("guest"):
                    boot(page)
                    page.eval_on_selector('[data-login="demo"]', "el => el.click()")
                    page.wait_for_timeout(3200)
                    page.screenshot(path=os.path.join(SHOT, "v68_guest_home_%s.png" % tag))
                    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
                    page.wait_for_timeout(700)
                    page.screenshot(path=os.path.join(SHOT, "v68_guest_teachers_%s.png" % tag))

                if want("customer"):
                    boot(page)
                    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
                    page.wait_for_timeout(3200)
                    page.screenshot(path=os.path.join(SHOT, "v68_home_%s.png" % tag))
                    for tab in ("teachers", "booking", "journal", "mypage"):
                        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % tab,
                                              "el => el.click()")
                        page.wait_for_timeout(650)
                        page.screenshot(path=os.path.join(SHOT, "v68_%s_%s.png" % (tab, tag)))
                        page.evaluate("window.scrollTo(0,0)")

                if want("login"):
                    boot(page)
                    page.eval_on_selector('#gateCta', "el => el.click()")
                    page.wait_for_timeout(600)
                    page.screenshot(path=os.path.join(SHOT, "v68_login1_%s.png" % tag))
                    page.eval_on_selector('#suPhone', "el => { el.value = '010-1234-5678'; el.dispatchEvent(new Event('input', {bubbles:true})); }")
                    page.eval_on_selector('#suSend', "el => el.click()")
                    page.wait_for_timeout(900)
                    page.screenshot(path=os.path.join(SHOT, "v68_login2_%s.png" % tag))
                    page.evaluate("""() => { const el = document.querySelector('#suVerify'); if (el) el.disabled = false; }""")
                    page.evaluate("""() => { const el = document.querySelector('#gateSheet'); if (el) el.classList.add('su-step-3'); }""")
                    page.eval_on_selector('#suVerify', "el => el.click()")
                    page.wait_for_timeout(900)
                    page.screenshot(path=os.path.join(SHOT, "v68_login3_%s.png" % tag))

                ctx.close()

        # 아주 크게 — 좁은 화면의 안전 확인
        if want("xl"):
            for (w, h) in ((320, 568), (390, 844)):
                ctx = ctx_for(b, w, h, "light", "xl")
                page = ctx.new_page()
                boot(page)
                page.screenshot(path=os.path.join(SHOT, "v68_gate_%d_xl.png" % w))
                page.eval_on_selector('[data-login="demo"]', "el => el.click()")
                page.wait_for_timeout(3200)
                page.screenshot(path=os.path.join(SHOT, "v68_guest_home_%d_xl.png" % w))
                ctx.close()
        b.close()
    print("done ->", SHOT)


if __name__ == "__main__":
    main()

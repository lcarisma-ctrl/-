#!/usr/bin/env python3
"""v65 · 관리자·선생님 화면 훑기 스크린샷(320·390·1280 × 라이트/다크)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview", "v65-sweep")


def main():
    os.makedirs(SHOT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for theme in ("light", "dark"):
            for w, h, mob in ((320, 568, True), (390, 844, True), (1280, 900, False)):
                for scale in ("md", "xl"):
                    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                        is_mobile=mob, has_touch=mob, locale="ko-KR")
                    ctx.add_init_script(
                        "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');"
                        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
                    page = ctx.new_page()
                    errs = []
                    page.on("pageerror", lambda e: errs.append(str(e)))
                    page.goto(URL)
                    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
                    page.wait_for_timeout(200)
                    # 관리자
                    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
                    page.wait_for_timeout(900)
                    page.screenshot(path=os.path.join(SHOT, "admin_%d_%s_%s.png" % (w, theme, scale)), full_page=False)
                    page.evaluate("() => { const s = document.querySelector('.screen.is-active'); if (s) s.scrollTop = 900; }")
                    page.wait_for_timeout(250)
                    page.screenshot(path=os.path.join(SHOT, "admin_scrolled_%d_%s_%s.png" % (w, theme, scale)))
                    # 선생님
                    page.evaluate("() => { try { localStorage.removeItem('ttokttok_signup_v1'); } catch(e){} }")
                    page.reload()
                    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
                    page.wait_for_timeout(300)
                    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
                    page.wait_for_timeout(900)
                    page.screenshot(path=os.path.join(SHOT, "partner_%d_%s_%s.png" % (w, theme, scale)))
                    if errs:
                        print("!! JS", w, theme, scale, errs[:2])
                    ctx.close()
        b.close()
    print("done")


if __name__ == "__main__":
    main()

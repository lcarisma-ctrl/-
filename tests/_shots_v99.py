#!/usr/bin/env python3
"""v99 화면 컷 — 보호자 홈(390·1280)·선생님 찾기·설정.

실행: python3 tests/_shots_v99.py [tag] → preview/{tag}_*.png
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
OUT = os.path.join(ROOT, "preview")
os.makedirs(OUT, exist_ok=True)
TAG = sys.argv[1] if len(sys.argv) > 1 else "v99"


def shoot(page, name, full=False):
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, f"{TAG}_{name}.png"), full_page=full)
    print("shot", name)


def scroll_h(page):
    return page.evaluate("() => { const m=document.querySelector('main')||document.scrollingElement; return m.scrollHeight; }")


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    for w, h, tag in ((390, 844, "390"), (1280, 900, "1280")):
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                            is_mobile=(w < 600), has_touch=(w < 600), locale="ko-KR")
        page = ctx.new_page()
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true")
        page.wait_for_timeout(700)
        shoot(page, f"gate_{tag}")
        page.click("#gateSignupLink")
        page.wait_for_timeout(500)
        page.click('[data-login="customer"]')
        page.wait_for_timeout(1500)
        shoot(page, f"home_{tag}")
        shoot(page, f"home_{tag}_full", full=True)
        print("home scroll", tag, scroll_h(page))
        # 선생님 찾기
        page.click('#homeSimple81 [data-go="teachers"]')
        page.wait_for_timeout(900)
        shoot(page, f"teachers_{tag}")
        print("teachers scroll", tag, scroll_h(page))
        page.click('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]')
        page.wait_for_timeout(500)
        page.click('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]')
        page.wait_for_timeout(600)
        shoot(page, f"me_{tag}")
        try:
            page.click("#mpSettings")
            page.wait_for_timeout(700)
            shoot(page, f"settings_{tag}")
            page.click("[data-settings-close]")
        except Exception as e:
            print("settings skip", e)
        ctx.close()
    b.close()

#!/usr/bin/env python3
"""v76 · 요소 상자·계산값을 콘솔로 읽는다(디테일 점검용).

실행: python3 tests/_box_v76.py <w> <h> <js-expression> [theme] [textsize] [login] [tab]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

w, h = int(sys.argv[1]), int(sys.argv[2])
expr = sys.argv[3]
theme = sys.argv[4] if len(sys.argv) > 4 else "light"
ts = sys.argv[5] if len(sys.argv) > 5 else "md"
login = sys.argv[6] if len(sys.argv) > 6 else "customer"
tab = sys.argv[7] if len(sys.argv) > 7 else ""
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttoktok_theme_v1','%s');localStorage.setItem('ttokttok_textsize_v1','%s');"
                        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, ts))
    page = ctx.new_page()
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(300)
    page.eval_on_selector('[data-login="%s"]' % login, "el => el.click()")
    page.wait_for_timeout(1400)
    if tab:
        page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (login, tab), "el => el.click()")
        page.wait_for_timeout(800)
    print(json.dumps(page.evaluate(expr), ensure_ascii=False, indent=1))
    b.close()

#!/usr/bin/env python3
"""v76 · 특정 화면 요소를 잘라 크게 찍어 본다(디테일 점검용).

실행: python3 tests/_zoom_v76.py <name> <w> <h> <sel> [theme] [textsize] [login] [tab]
예:  python3 tests/_zoom_v76.py rail 768 1024 "#teacherFilters" light md customer teachers
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

name = sys.argv[1]
w, h = int(sys.argv[2]), int(sys.argv[3])
sel = sys.argv[4]
theme = sys.argv[5] if len(sys.argv) > 5 else "light"
ts = sys.argv[6] if len(sys.argv) > 6 else "md"
login = sys.argv[7] if len(sys.argv) > 7 else "customer"
tab = sys.argv[8] if len(sys.argv) > 8 else ""
pad = int(sys.argv[9]) if len(sys.argv) > 9 else 16

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
OUT = os.path.join(ROOT, "preview", "v76_zoom")
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=w < 1000,
                        has_touch=w < 1000, locale="ko-KR")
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
    if sel != "-":
        el = page.query_selector(sel)
        if not el:
            print("NOT FOUND", sel)
            sys.exit(2)
        box = el.bounding_box()
        print("box", box)
        clip = {"x": max(box["x"] - pad, 0), "y": max(box["y"] - pad, 0),
                "width": min(box["width"] + pad * 2, w), "height": box["height"] + pad * 2}
        page.screenshot(path=os.path.join(OUT, name + ".png"), clip=clip)
    else:
        page.screenshot(path=os.path.join(OUT, name + ".png"))
    print("saved", os.path.join(OUT, name + ".png"))
    b.close()

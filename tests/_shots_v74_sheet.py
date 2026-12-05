#!/usr/bin/env python3
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("LD_LIBRARY_PATH","/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
OUT = os.path.join(ROOT, "preview", "v74_probe"); os.makedirs(OUT, exist_ok=True)
tag = sys.argv[1] if len(sys.argv) > 1 else "before"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files","--font-render-hinting=none"])
    for w,h,ts in ((320,568,"md"),(320,568,"xl"),(390,844,"xl"),(1280,900,"md"),(390,844,"md")):
        ctx = b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=w<1000, has_touch=w<1000, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ts)
        page = ctx.new_page(); page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        page.wait_for_timeout(120)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()"); page.wait_for_timeout(400)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()"); page.wait_for_timeout(500)
        page.evaluate("() => { const b = document.querySelector('#teacherList [data-teacher-open]'); if (b) b.click(); }")
        page.wait_for_timeout(700)
        el = page.query_selector("#teacherSheet .sheet-head") or page.query_selector(".sheet.is-open .sheet-head")
        if el: el.screenshot(path=os.path.join(OUT, "sheethead_%s_%d_%s.png" % (tag, w, ts)))
        ctx.close()
    b.close()
print("saved", tag)

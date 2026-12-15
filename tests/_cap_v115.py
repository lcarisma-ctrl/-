#!/usr/bin/env python3
"""v115 캡처 — 아주 크게(xl) 시작 화면 390·1280·320, 320 아주 크게 위치 안내, 기본(md) 시작 화면 대조."""
import os

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttokttok-v115"
os.makedirs(OUT, exist_ok=True)


def run(b, W, H, mob, tag, scale="xl", file_url=None, teachers=False):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                        is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');}catch(e){}" % scale)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(file_url or URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(420)
    if teachers:
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(420)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(500)
    page.screenshot(path=f"{OUT}/{tag}.png")
    box = page.evaluate("""() => { const g = document.getElementById('entryGate');
      const bar = document.getElementById('gpsBar');
      return {gateSh: g ? g.scrollHeight : 0, gateCh: g ? g.clientHeight : 0,
              gpsH: bar ? Math.round(bar.getBoundingClientRect().height) : 0,
              docW: document.documentElement.scrollWidth}; }""")
    print(tag, box, "errs", errs[:1])
    ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    run(b, 390, 844, True, "v115-390-xl-gate")
    run(b, 1280, 900, False, "v115-1280-xl-gate")
    run(b, 320, 568, True, "v115-320-xl-gate")
    run(b, 320, 568, True, "v115-320-xl-teachers-gps", teachers=True)
    run(b, 390, 844, True, "v115-390-md-gate", scale="md")
    b.close()

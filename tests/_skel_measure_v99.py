#!/usr/bin/env python3
"""v99 · 선생님 카드 높이 중앙값 — 스켈레톤 기본표(SKEL_HEIGHTS) 재실측용."""
import os, statistics
ROOT = "/workspace/work/ttokttok-v80"
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright

URL = "file://" + ROOT + "/index.html?auth=demo&intro=0&skipTutorial=1"
WIDTHS = [320, 340, 360, 375, 390, 414, 430, 768, 1024, 1100, 1200, 1280]
SCALES = ["md", "lg", "xl"]

with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    table = {}
    for w in WIDTHS:
        row = []
        for sc in SCALES:
            ctx = b.new_context(viewport={"width": w, "height": 1000}, device_scale_factor=1,
                                is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % sc)
            page = ctx.new_page()
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.wait_for_timeout(200)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(1400)
            page.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
            page.wait_for_timeout(1600)
            hs = page.evaluate("""() => [...document.querySelectorAll('#teacherList .teacher')]
              .filter(c => !c.classList.contains('is-skel'))
              .map(c => Math.round(c.getBoundingClientRect().height)).filter(h => h > 1)""")
            med = int(round(statistics.median(hs))) if hs else 0
            row.append(med)
            print(w, sc, hs[:6], '->', med, flush=True)
            ctx.close()
        table[w] = row
    b.close()

print("\nSKEL_HEIGHTS = {")
line = "      "
for w, row in table.items():
    piece = "%d: %s, " % (w, row)
    if len(line) + len(piece) > 110:
        print(line.rstrip()); line = "      "
    line += piece
print(line.rstrip().rstrip(","))
print("    };")

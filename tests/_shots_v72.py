#!/usr/bin/env python3
"""v72 · 전/후 스크린샷 — v71 빌드(--before)와 v72 빌드(--after)에서 같은 세 장면."""
import os, sys
ROOT = "/workspace/work/ttokttok-v72"
os.environ["LD_LIBRARY_PATH"] = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

which = "before" if "--before" in sys.argv else "after"
BASE = "/workspace/work/ttokttok-v71/index.html" if which == "before" else ROOT + "/index.html"
URL = "file://" + BASE + "?auth=demo&intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttokttok-v72"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

    def ctx_for(w, h, ts="md", theme="light"):
        c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 1000 else 1,
                          is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
        c.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');"
                          "localStorage.setItem('ttokttok_textsize_v1','%s');"
                          "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, ts))
        return c

    def login(pg):
        pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000); pg.wait_for_timeout(250)
        pg.eval_on_selector('[data-login="customer"]', "el => el.click()"); pg.wait_for_timeout(2300)

    # ① 선생님 시트 머리 — 320 아주 크게
    c = ctx_for(320, 568, "xl"); pg = c.new_page(); login(pg)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()"); pg.wait_for_timeout(900)
    pg.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()"); pg.wait_for_timeout(800)
    pg.screenshot(path=os.path.join(OUT, "v72_teacher_sheet_320_xl_%s.png" % which)); c.close()

    # ② 1280 레일 묶음 머리글
    c = ctx_for(1280, 900); pg = c.new_page(); login(pg)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()"); pg.wait_for_timeout(900)
    pg.screenshot(path=os.path.join(OUT, "v72_rail_1280_%s.png" % which)); c.close()

    # ③ 예약 3단계 — 12회권 선택 후 (1280)
    for w, h, ts in ((1280, 900, "md"), (320, 568, "md")):
        c = ctx_for(w, h, ts); pg = c.new_page(); login(pg)
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()"); pg.wait_for_timeout(700)
        pg.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()"); pg.wait_for_timeout(160)
        pg.select_option("#bookDistrict", "강남구"); pg.fill("#bookAddress", "대치동 123-4, 101동 1203호")
        pg.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
        pg.eval_on_selector('[data-next="1"]', "el => el.click()"); pg.wait_for_timeout(520)
        pg.eval_on_selector("#bookDates .date-chip", "el => el.click()"); pg.wait_for_timeout(170)
        pg.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
        pg.eval_on_selector('[data-next="2"]', "el => el.click()"); pg.wait_for_timeout(620)
        pg.evaluate("""() => { const el = document.querySelector('#passList [data-pass="p12"]'); if (el) el.scrollIntoView({block:'nearest'}); }""")
        pg.wait_for_timeout(300)
        pg.eval_on_selector('#passList [data-pass="p12"]', "el => el.click()"); pg.wait_for_timeout(1100)
        pg.screenshot(path=os.path.join(OUT, "v72_book3_p12_%d_%s.png" % (w, which))); c.close()

    b.close()
print("saved to", OUT)

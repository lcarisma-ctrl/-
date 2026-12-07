#!/usr/bin/env python3
"""v78 · 대표 전후 스크린샷 — /workspace/downloads/ttokttok-v78/.
v77(기준선 폴더)과 v78을 같은 조건으로 찍는다: 768 1단계 · 5장 회차권 · 2단계 부산.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = sys.argv[1] if len(sys.argv) > 1 else "/workspace/work/ttokttok-v77"
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

OUT = "/workspace/downloads/ttokttok-v78"
os.makedirs(OUT, exist_ok=True)


def url(folder, fresh=False):
    u = "file://" + os.path.join(folder, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
    return u + ("&fresh=1" if fresh else "")


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def ctx_for(w, h, theme="light", scale="md"):
            c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 700 else 1,
                              is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
            c.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');"
                              "localStorage.setItem('ttokttok_textsize_v1','%s');"
                              "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            return c

        def boot(pg, folder, fresh=False):
            pg.goto(url(folder, fresh))
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            pg.wait_for_timeout(280)
            pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
            pg.wait_for_timeout(1800)
            pg.eval_on_selector('.tabbtn[data-tab="booking"]', "el => el.click()")
            pg.wait_for_timeout(600)

        def fill(pg, prov="서울", dist="강남구", addr="대치동 123-4, 101동 1203호"):
            pg.eval_on_selector('#provinceQuick [data-prov="%s"]' % prov, "el => el.click()")
            pg.wait_for_timeout(200)
            pg.select_option("#bookDistrict", dist)
            pg.fill("#bookAddress", addr)
            pg.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            pg.eval_on_selector('[data-next="1"]', "el => el.click()")
            pg.wait_for_timeout(520)

        def to_step3(pg):
            pg.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            pg.wait_for_timeout(180)
            pg.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
            pg.eval_on_selector('[data-next="2"]', "el => el.click()")
            pg.wait_for_timeout(700)

        for folder, tag in ((BASE, "before"), (ROOT, "after")):
            # 768 1단계
            c = ctx_for(768, 1024)
            pg = c.new_page()
            boot(pg, folder)
            h = pg.evaluate("() => Math.round(document.querySelector('#wstep-1').getBoundingClientRect().height)")
            print(tag, "768 1단계 높이", h)
            pg.screenshot(path=os.path.join(OUT, "v78_%s_book1_768_light.png" % tag))
            c.close()

            # 768·1280 회차권 5장
            for (w, hh, pl) in ((768, 1024, ""), (1280, 900, "_1280")):
                c = ctx_for(w, hh)
                pg = c.new_page()
                boot(pg, folder, fresh=True)
                fill(pg)
                to_step3(pg)
                g = pg.evaluate("""() => {
                  const cards=[...document.querySelectorAll('#passList .pass')].map(c=>{const r=c.getBoundingClientRect();
                    return {id:c.dataset.pass, top:Math.round(r.top), w:Math.round(r.width)};});
                  return {n:cards.length, cards,
                          step: Math.round(document.querySelector('#wstep-3').getBoundingClientRect().height)};
                }""")
                print(tag, "%d 회차권" % w, g["n"], g["step"], g["cards"])
                pg.screenshot(path=os.path.join(OUT, "v78_%s_book3_%d_five%s.png" % (tag, w, pl)))
                c.close()

        # 2단계 부산 — v78만
        for (w, hh, theme, scale) in ((390, 844, "light", "md"), (768, 1024, "light", "md"), (320, 568, "light", "xl")):
            c = ctx_for(w, hh, theme, scale)
            pg = c.new_page()
            boot(pg, ROOT)
            fill(pg, "부산", "해운대구", "우동 123-4, 101동 1203호")
            try:
                pg.eval_on_selector("#book2Scope", "el => el.scrollIntoView({block:'center'})")
            except Exception:
                pass
            pg.wait_for_timeout(400)
            n = "_%d%s%s" % (w, "_xl" if scale == "xl" else "", "_" + theme if theme != "light" else "")
            pg.screenshot(path=os.path.join(OUT, "v78_after_book2_busan%s.png" % n))
            c.close()

        # 다크 모드 768 회차권 5장
        c = ctx_for(768, 1024, "dark")
        pg = c.new_page()
        boot(pg, ROOT, fresh=True)
        fill(pg)
        to_step3(pg)
        pg.screenshot(path=os.path.join(OUT, "v78_after_book3_768_five_dark.png"))
        c.close()
        b.close()


main()

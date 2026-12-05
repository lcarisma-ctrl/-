#!/usr/bin/env python3
"""v73 · 대표 스크린샷 — 전(v72 라이브)/후(v73 로컬) 비교용.

  python3 tests/_shots_v73.py before https://lcarisma-ctrl.github.io/-/?v=72
  python3 tests/_shots_v73.py after
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

WHICH = (sys.argv[1] if len(sys.argv) > 1 else "after").strip()
BASE = sys.argv[2] if len(sys.argv) > 2 else ("file://" + os.path.join(ROOT, "index.html"))
URL = BASE + ("&" if "?" in BASE else "?") + "auth=demo&intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttokttok-v73"
os.makedirs(OUT, exist_ok=True)


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, "%s_%s.png" % (WHICH, name)))
    print("shot", WHICH, name, flush=True)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def make(w, h, scale="md", theme="light"):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 1000 else 1,
                                is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
            ctx.add_init_script(
                "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            page = ctx.new_page()
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
            page.wait_for_timeout(300)
            return ctx, page

        def login(page, who="customer"):
            page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
            page.wait_for_timeout(2300)

        def tab(page, mode, t, wait=800):
            page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
            page.wait_for_timeout(wait)

        # 1) 선생님 시트 머리
        for (w, h, scale, theme, nm) in ((320, 568, "md", "light", "teacher_sheet_320_md"),
                                         (320, 568, "xl", "light", "teacher_sheet_320_xl"),
                                         (390, 844, "xl", "dark", "teacher_sheet_390_xl_dark"),
                                         (1280, 900, "md", "light", "teacher_sheet_1280_md")):
            ctx, page = make(w, h, scale, theme)
            login(page)
            tab(page, "customer", "teachers", 950)
            page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
            page.wait_for_timeout(800)
            shot(page, nm)
            ctx.close()

        # 2) 예약 3단계 — 8회권 선택 후
        def to_step3(page):
            tab(page, "customer", "booking", 750)
            page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
            page.wait_for_timeout(180)
            page.select_option("#bookDistrict", "강남구")
            page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
            page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            page.eval_on_selector('[data-next="1"]', "el => el.click()")
            page.wait_for_timeout(520)
            page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            page.wait_for_timeout(180)
            page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
            page.eval_on_selector('[data-next="2"]', "el => el.click()")
            page.wait_for_timeout(650)

        for (w, h, scale, theme, nm) in ((320, 568, "md", "light", "book3_pick8_320"),
                                         (320, 568, "md", "dark", "book3_pick8_320_dark"),
                                         (390, 844, "md", "light", "book3_pick8_390"),
                                         (1280, 900, "md", "light", "book3_pick8_1280")):
            ctx, page = make(w, h, scale, theme)
            login(page)
            to_step3(page)
            page.evaluate("""() => { const el = document.querySelector('#passList [data-pass="p8"]');
                                     if (el) el.scrollIntoView({block: 'nearest'}); }""")
            page.wait_for_timeout(300)
            page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
            page.wait_for_timeout(1100)
            shot(page, nm)
            ctx.close()

        # 3) 선생님 내 정보 카드
        for (w, h, scale, nm) in ((320, 568, "md", "profile_320_md"), (320, 568, "xl", "profile_320_xl")):
            ctx, page = make(w, h, scale, "light")
            login(page, "therapist")
            tab(page, "therapist", "tp-mypage", 800)
            page.evaluate("() => window.scrollTo(0, 0)")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, "%s_%s.png" % (WHICH, nm)),
                            clip={"x": 0, "y": 150, "width": w, "height": 300})
            print("shot", WHICH, nm, flush=True)
            ctx.close()

        b.close()


main()

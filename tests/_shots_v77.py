#!/usr/bin/env python3
"""v77 · 상태별 스크린샷 (마감 9차) — 수도권 안내·회차권 2열·선생님 태그.

실행: python3 tests/_shots_v77.py --out=v77_before [--vp=320,390,768,1280]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
OUT_DIR = os.environ.get("SHOT_DIR", "/workspace/downloads/ttokttok-v77")
OUT = "v77"
VPS = [(320, 568), (390, 844), (768, 1024), (1280, 900)]
THEMES = ["light"]
for a in sys.argv[1:]:
    if a.startswith("--out="):
        OUT = a.split("=", 1)[1]
    if a.startswith("--vp="):
        H = {320: 568, 360: 740, 390: 844, 768: 1024, 1280: 900}
        VPS = [(int(x), H[int(x)]) for x in a.split("=", 1)[1].split(",")]
    if a.startswith("--themes="):
        THEMES = a.split("=", 1)[1].split(",")

os.makedirs(OUT_DIR, exist_ok=True)


def shot(page, name):
    page.screenshot(path=os.path.join(OUT_DIR, "%s_%s.png" % (OUT, name)))


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(300)


def login(page, who="customer"):
    boot(page)
    page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
    page.wait_for_timeout(2200)


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in VPS:
            for theme in THEMES:
                tag = "%d_%s" % (w, theme)
                ctx = b.new_context(viewport={"width": w, "height": h},
                                    device_scale_factor=2 if w < 1000 else 1,
                                    is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');"
                                    "localStorage.setItem('ttokttok_textsize_v1','md');"
                                    "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % theme)
                page = ctx.new_page()
                login(page)

                # 선생님 카드
                page.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
                page.wait_for_timeout(800)
                shot(page, "teachers_" + tag)
                page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
                page.wait_for_timeout(800)
                shot(page, "teacher_sheet_" + tag)
                page.keyboard.press("Escape")
                page.wait_for_timeout(300)

                # 예약 1단계 — 수도권 안내
                page.eval_on_selector('.tabbtn[data-tab="booking"]', "el => el.click()")
                page.wait_for_timeout(500)
                shot(page, "book1_" + tag)
                # 비수도권 안내
                page.eval_on_selector('#provinceQuick [data-prov="부산"]', "el => el.click()")
                page.wait_for_timeout(350)
                shot(page, "book1_busan_" + tag)
                page.eval_on_selector('#bookScopeNotify', "el => el.click()")
                page.wait_for_timeout(350)
                shot(page, "book1_busan_notify_" + tag)

                # 예약 3단계 — 회차권 (토스트가 사라진 뒤에 찍는다)
                page.wait_for_timeout(3600)
                page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
                page.wait_for_timeout(200)
                page.select_option("#bookDistrict", "강남구")
                page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
                page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
                page.eval_on_selector('[data-next="1"]', "el => el.click()")
                page.wait_for_timeout(500)
                page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
                page.wait_for_timeout(150)
                page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
                page.eval_on_selector('[data-next="2"]', "el => el.click()")
                page.wait_for_timeout(550)
                shot(page, "book3_" + tag)
                page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
                page.wait_for_timeout(300)
                shot(page, "book3_pick_" + tag)
                page.eval_on_selector('[data-next="3"]', "el => el.click()")
                page.wait_for_timeout(600)
                shot(page, "book4_" + tag)
                ctx.close()
        b.close()
    print("→", OUT_DIR, OUT)


if __name__ == "__main__":
    main()

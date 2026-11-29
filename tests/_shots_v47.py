#!/usr/bin/env python3
"""v47 캡처 — 데스크톱 방향키 이동·빈 자리 안내·스켈레톤(라이트/다크)·1024·태블릿·휴대폰.

사용: python3 tests/_shots_v47.py [outdir]
"""
import os
import sys

os.environ["LD_LIBRARY_PATH"] = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "preview", "v47-audit")
os.makedirs(OUT, exist_ok=True)


def snap(pg, name):
    pg.screenshot(path=os.path.join(OUT, name + ".png"))


def open_page(b, w, h, mobile, theme=None, query="?intro=0"):
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1 if w >= 768 else 2,
                        is_mobile=mobile, has_touch=mobile, locale="ko-KR")
    if theme:
        ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
    pg = ctx.new_page()
    pg.goto(URL + query)
    pg.wait_for_function("window.__ttokttokBooted===true", timeout=30000)
    pg.wait_for_timeout(700)
    return ctx, pg


def enter(pg, role="customer", tab=None, mode="customer"):
    pg.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
    pg.wait_for_timeout(700)
    if tab:
        pg.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, tab), "el => el.click()")
        pg.wait_for_timeout(500)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        # 1280 — 빈 자리 안내 · 방향키로 연 프로필
        ctx, pg = open_page(b, 1280, 900, False)
        enter(pg, tab="teachers")
        snap(pg, "1280_teachers_empty")
        pg.eval_on_selector("#teacherList .teacher", "el => el.focus()")
        pg.keyboard.press("ArrowDown")
        pg.wait_for_timeout(400)
        snap(pg, "1280_teachers_kbd")
        pg.keyboard.press("ArrowDown")
        pg.wait_for_timeout(400)
        snap(pg, "1280_teachers_kbd2")
        ctx.close()

        # 1280 — 스켈레톤(목록·프로필 열)
        ctx, pg = open_page(b, 1280, 900, False, query="?intro=0&skel=1&skelms=4000")
        enter(pg, tab="teachers")
        pg.wait_for_timeout(200)
        snap(pg, "1280_skel_list")
        pg.eval_on_selector("#teacherList .teacher.is-skel", "el => el.click()")
        pg.wait_for_timeout(250)
        snap(pg, "1280_skel_pane")
        ctx.close()

        # 1280 다크 — 스켈레톤
        ctx, pg = open_page(b, 1280, 900, False, theme="dark", query="?intro=0&skel=1&skelms=4000")
        enter(pg, tab="teachers")
        pg.wait_for_timeout(250)
        snap(pg, "1280_dark_skel")
        ctx.close()

        # 관리자 — 로딩 표시 시연 스위치
        ctx, pg = open_page(b, 1280, 900, False)
        pg.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
        pg.wait_for_timeout(150)
        pg.eval_on_selector('[data-login="admin"]', "el => el.click()")
        pg.wait_for_timeout(800)
        pg.eval_on_selector("#adminSkelSec", "el => el.scrollIntoView({block: 'center'})")
        pg.wait_for_timeout(400)
        snap(pg, "1280_dark_admin_light")
        ctx.close()

        # 1024 · 768 · 390 · 320
        for w, h, mob in ((1024, 900, False), (768, 1024, True), (390, 844, True), (320, 568, True)):
            ctx, pg = open_page(b, w, h, mob)
            enter(pg, tab="teachers")
            snap(pg, "%d_teachers" % w)
            ctx.close()

        # 390 다크 — 카드
        ctx, pg = open_page(b, 390, 844, True, theme="dark")
        enter(pg, tab="teachers")
        snap(pg, "390_dark_teachers")
        ctx.close()

        b.close()
    print("saved to", OUT)


if __name__ == "__main__":
    main()

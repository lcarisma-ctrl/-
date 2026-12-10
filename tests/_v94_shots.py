#!/usr/bin/env python3
"""v94 캡처 — 변경 전/후 비교용 주요 화면 (390 · 1280)."""
import os
import sys

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
TAG = sys.argv[2] if len(sys.argv) > 2 else "before"
OUT = "/workspace/downloads/ttokttok-v94/" + TAG
os.makedirs(OUT, exist_ok=True)
URL = "file://" + os.path.join(ROOT, FILE) + "?auth=demo&intro=0&skipTutorial=1"


def shot(pg, name, full=False):
    pg.screenshot(path=os.path.join(OUT, name + ".png"), full_page=full)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

    def page(w=390, h=844):
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True,
                            has_touch=True, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        pg.wait_for_timeout(600)
        return ctx, pg

    ctx, pg = page()
    pg.evaluate("() => { const g = document.getElementById('entryGate'); if (g) g.classList.add('is-open'); }")
    pg.wait_for_timeout(300)
    shot(pg, "390-01-gate")
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(900)
    shot(pg, "390-02-home")
    shot(pg, "390-02b-home-full", True)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    pg.wait_for_timeout(900)
    shot(pg, "390-03-teachers")
    shot(pg, "390-03b-teachers-full", True)
    pg.evaluate("() => { const f = document.querySelector('#teacherFilterToggle'); if (f) f.click(); }")
    pg.wait_for_timeout(300)
    shot(pg, "390-03c-teachers-filter-open", True)
    pg.eval_on_selector("#teacherList [data-teacher-open]", "el => el.click()")
    pg.wait_for_timeout(600)
    shot(pg, "390-04-teacher-sheet")
    shot(pg, "390-04b-teacher-sheet-full", True)
    pg.evaluate("() => { const x = document.querySelector('#teacherSheet [data-teacher-close]'); if (x) x.click(); }")
    pg.wait_for_timeout(300)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
    pg.wait_for_timeout(600)
    shot(pg, "390-05-booking1")
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
    pg.wait_for_timeout(600)
    shot(pg, "390-06-journal", True)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
    pg.wait_for_timeout(600)
    shot(pg, "390-07-mypage", True)
    ctx.close()

    ctx, pg = page(1280, 900)
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(800)
    shot(pg, "1280-01-home")
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    pg.wait_for_timeout(900)
    shot(pg, "1280-02-teachers")
    ctx.close()

    ctx, pg = page()
    pg.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    pg.wait_for_timeout(900)
    shot(pg, "390-10-tp-home", True)
    pg.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="tp-schedule"]', "el => el.click()")
    pg.wait_for_timeout(700)
    shot(pg, "390-11-tp-schedule", True)
    pg.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="tp-journal"]', "el => el.click()")
    pg.wait_for_timeout(600)
    shot(pg, "390-12-tp-journal", True)
    pg.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="tp-settle"]', "el => el.click()")
    pg.wait_for_timeout(600)
    shot(pg, "390-13-tp-settle", True)
    ctx.close()

    ctx, pg = page()
    pg.eval_on_selector('[data-login="admin"]', "el => el.click()")
    pg.wait_for_timeout(900)
    shot(pg, "390-20-admin-today", True)
    for tab in ("sched", "settle", "cs"):
        pg.eval_on_selector('[data-s88="admin:%s"]' % tab, "el => el.click()")
        pg.wait_for_timeout(600)
        shot(pg, "390-21-admin-" + tab, True)
    ctx.close()
    b.close()
print("done", OUT)

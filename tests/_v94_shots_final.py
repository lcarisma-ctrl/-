#!/usr/bin/env python3
"""v94 최종 캡처 — 홈·첫 화면·상품 페이지·검색·필터·채팅·관리자·선생님.
실행: cd tests && python3 _v94_shots_final.py
"""
import os

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/ttokttok-v94"
os.makedirs(OUT, exist_ok=True)
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"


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

    # 1) 첫 화면(가격 없음) → 상품 페이지 → 비회원 예약
    ctx, pg = page()
    pg.evaluate("() => { const g = document.getElementById('entryGate'); if (g) g.classList.add('is-open'); }")
    pg.wait_for_timeout(300)
    shot(pg, "94-390-01-first-screen")
    pg.eval_on_selector("#gateProductLink94", "e => e.click()")
    pg.wait_for_timeout(400)
    shot(pg, "94-390-02-product-top")
    shot(pg, "94-390-02b-product-full", True)
    pg.eval_on_selector("#gateGuestBook93", "e => e.click()")
    pg.wait_for_timeout(900)
    shot(pg, "94-390-03-product-to-guest-booking")
    ctx.close()

    # 2) 홈(새 구성) · FAB · 채팅 · 내 정보
    ctx, pg = page()
    pg.eval_on_selector('[data-login="customer"]', "e => e.click()")
    pg.wait_for_timeout(900)
    shot(pg, "94-390-04-home")
    pg.evaluate("() => window.scrollTo(0, 620)")
    pg.wait_for_timeout(300)
    shot(pg, "94-390-05-home-fab")
    pg.eval_on_selector('.tabbtn[data-tab="chat"]', "e => e.click()")
    pg.wait_for_timeout(500)
    shot(pg, "94-390-06-chat")
    pg.eval_on_selector('.tabbtn[data-tab="booking"]', "e => e.click()")
    pg.wait_for_timeout(500)
    shot(pg, "94-390-07-booking-tab")
    pg.eval_on_selector('.tabbtn[data-tab="mypage"]', "e => e.click()")
    pg.wait_for_timeout(500)
    shot(pg, "94-390-08-mypage-tab")
    ctx.close()

    # 3) 선생님 검색 — 초기·자동완성·필터 시트·적용·0건·시트
    ctx, pg = page()
    pg.eval_on_selector('[data-login="customer"]', "e => e.click()")
    pg.wait_for_timeout(700)
    pg.eval_on_selector('.tabbtn[data-tab="teachers"]', "e => e.click()")
    pg.wait_for_timeout(900)
    shot(pg, "94-390-09-search-initial")
    pg.evaluate("() => { const i = document.getElementById('homeSearch'); i.focus(); }")
    pg.wait_for_timeout(350)
    shot(pg, "94-390-10-search-suggest")
    pg.fill("#homeSearch", "박")
    pg.wait_for_timeout(400)
    shot(pg, "94-390-11-search-autocomplete")
    pg.eval_on_selector("#teacherFilterBtn94", "e => e.click()")
    pg.wait_for_timeout(500)
    shot(pg, "94-390-12-filter-sheet")
    pg.eval_on_selector('#tf94Years [data-f94-years="15"]', "e => e.click()")
    pg.wait_for_timeout(200)
    pg.eval_on_selector("#tf94Apply", "e => e.click()")
    pg.wait_for_timeout(400)
    pg.evaluate("() => window.scrollTo(0, 0)")
    pg.wait_for_timeout(200)
    shot(pg, "94-390-13-applied-chips")
    pg.eval_on_selector('[data-s94-clear="all"]', "e => e.click()")
    pg.wait_for_timeout(300)
    pg.eval_on_selector("#teacherFilterBtn94", "e => e.click()")
    pg.wait_for_timeout(300)
    pg.eval_on_selector('#tf94Years [data-f94-years="15"]', "e => e.click()")
    pg.eval_on_selector('#tf94Days [data-f94-day="일"]', "e => e.click()")
    pg.eval_on_selector("#tf94Apply", "e => e.click()")
    pg.wait_for_timeout(400)
    pg.evaluate("() => window.scrollTo(0, 300)")
    pg.wait_for_timeout(200)
    shot(pg, "94-390-14-zero-state")
    pg.eval_on_selector("#teacherEmptyReset94", "e => e.click()")
    pg.wait_for_timeout(400)
    pg.eval_on_selector("#teacherList [data-teacher-open]", "e => e.click()")
    pg.wait_for_timeout(600)
    shot(pg, "94-390-15-teacher-sheet")
    shot(pg, "94-390-15b-teacher-sheet-full", True)
    ctx.close()

    # 4) 관리자 세그먼트·선생님 요약(가로 슬라이드)·달력
    ctx, pg = page()
    pg.eval_on_selector('[data-login="admin"]', "e => e.click()")
    pg.wait_for_timeout(900)
    shot(pg, "94-390-16-admin-today")
    pg.eval_on_selector('[data-s88="admin:sched"]', "e => e.click()")
    pg.wait_for_timeout(500)
    shot(pg, "94-390-17-admin-schedule")
    ctx.close()

    ctx, pg = page()
    pg.eval_on_selector('[data-login="therapist"]', "e => e.click()")
    pg.wait_for_timeout(900)
    shot(pg, "94-390-18-tp-home")
    pg.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="tp-schedule"]', "e => e.click()")
    pg.wait_for_timeout(600)
    shot(pg, "94-390-19-tp-calendar")
    pg.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="tp-journal"]', "e => e.click()")
    pg.wait_for_timeout(600)
    shot(pg, "94-390-20-tp-journal")
    ctx.close()

    # 5) 320 · 1280 확인
    ctx, pg = page(320, 568)
    pg.eval_on_selector('[data-login="customer"]', "e => e.click()")
    pg.wait_for_timeout(800)
    shot(pg, "94-320-01-home")
    pg.eval_on_selector('.tabbtn[data-tab="teachers"]', "e => e.click()")
    pg.wait_for_timeout(700)
    shot(pg, "94-320-02-search")
    ctx.close()

    ctx, pg = page(1280, 900)
    pg.eval_on_selector('[data-login="customer"]', "e => e.click()")
    pg.wait_for_timeout(800)
    shot(pg, "94-1280-01-home")
    pg.eval_on_selector('.tabbtn[data-tab="teachers"]', "e => e.click()")
    pg.wait_for_timeout(900)
    shot(pg, "94-1280-02-search-rail")
    pg.eval_on_selector('[data-go="product"]', "e => e.click()")
    pg.wait_for_timeout(600)
    shot(pg, "94-1280-03-product")
    ctx.close()
    b.close()
print("done", OUT)

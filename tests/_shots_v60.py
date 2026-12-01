#!/usr/bin/env python3
"""v60 대표 스크린샷 — ④ 재활 목표 그래프 · ⑤ 추천 근거 카드 · ⑥ 전화 예약 콜백.

실행: python3 tests/_shots_v60.py
결과: preview/v60_*.png (프로젝트 preview/에도 2~3장 복사)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html")
SHOT = os.path.join(ROOT, "preview")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def ctx_for(w, h, theme="light", ts="md"):
            mob = w <= 500
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                      is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script("""try{localStorage.setItem('ttokttok_theme_v1','%s');localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}""" % (theme, ts))
            return ctx

        def boot(page, role):
            page.goto(URL + "?intro=0&skipTutorial=1")
            page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            page.wait_for_timeout(300)
            page.eval_on_selector("#gateCta", "el => el.click()")
            page.wait_for_timeout(120)
            page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
            page.wait_for_timeout(700)

        def tab(page, name):
            page.eval_on_selector('.tabbtn[data-tab="%s"]' % name, "el => el.click()")
            page.wait_for_timeout(320)

        def snap(page, name):
            page.screenshot(path=os.path.join(SHOT, "v60_%s.png" % name))
            print("shot", name)

        # 390 라이트 — 보호자 목표 카드
        for theme in ("light", "dark"):
            ctx = ctx_for(390, 844, theme)
            page = ctx.new_page()
            boot(page, "customer")
            tab(page, "journal")
            page.eval_on_selector("#goalCard", "el => el.scrollIntoView({block:'center'})")
            page.wait_for_timeout(350)
            snap(page, "goal_card_390_%s" % theme)
            page.eval_on_selector("#goalOpen", "el => el.click()")
            page.wait_for_timeout(420)
            snap(page, "goal_sheet_390_%s" % theme)
            ctx.close()

        # 320 아주 크게 — 목표 카드
        ctx = ctx_for(320, 568, "light", "xl")
        page = ctx.new_page()
        boot(page, "customer")
        tab(page, "journal")
        page.eval_on_selector("#goalCard", "el => el.scrollIntoView({block:'start'})")
        page.wait_for_timeout(350)
        snap(page, "goal_card_320_xl_light")
        ctx.close()

        # 선생님 — 목표 카드 + 2분 일지 점수
        ctx = ctx_for(390, 844)
        page = ctx.new_page()
        boot(page, "therapist")
        tab(page, "tp-journal")
        page.eval_on_selector("#tpGoalCard", "el => el.scrollIntoView({block:'start'})")
        page.wait_for_timeout(320)
        snap(page, "teacher_goal_card_390")
        page.eval_on_selector("#qlGoals", "el => el.scrollIntoView({block:'center'})")
        page.wait_for_timeout(320)
        page.evaluate("() => { const l=[...document.querySelectorAll('#qlGoals [data-qgoal]')]; if(l[2]) l[2].click(); if(l[7]) l[7].click(); }")
        page.wait_for_timeout(220)
        snap(page, "teacher_goal_score_390")
        ctx.close()

        # 근거 카드 — 390 접힘/펼침, 320 아주 크게, 1280
        ctx = ctx_for(390, 844)
        page = ctx.new_page()
        boot(page, "customer")
        tab(page, "teachers")
        page.wait_for_timeout(420)
        page.eval_on_selector("#whyPickCard", "el => el.scrollIntoView({block:'start'})")
        page.wait_for_timeout(300)
        snap(page, "why_card_390")
        page.eval_on_selector("#whyToggle", "el => el.click()")
        page.wait_for_timeout(360)
        snap(page, "why_card_open_390")
        ctx.close()

        ctx = ctx_for(320, 568, "dark", "xl")
        page = ctx.new_page()
        boot(page, "customer")
        tab(page, "teachers")
        page.wait_for_timeout(500)
        page.eval_on_selector("#whyPickCard", "el => el.scrollIntoView({block:'start'})")
        page.wait_for_timeout(320)
        snap(page, "why_card_320_xl_dark")
        ctx.close()

        for theme in ("light", "dark"):
            ctx = ctx_for(1280, 900, theme)
            page = ctx.new_page()
            boot(page, "customer")
            tab(page, "teachers")
            page.wait_for_timeout(520)
            snap(page, "why_card_1280_%s" % theme)
            ctx.close()

        # 전화 예약 — 카드(예약 화면) + 시트
        ctx = ctx_for(390, 844)
        page = ctx.new_page()
        boot(page, "customer")
        tab(page, "booking")
        page.wait_for_timeout(320)
        snap(page, "call_card_390")
        page.eval_on_selector("#callBookingOpen", "el => el.click()")
        page.wait_for_timeout(420)
        snap(page, "call_sheet_390")
        ctx.close()

        # 관리자 — 콜백 큐
        for theme in ("light", "dark"):
            ctx = ctx_for(390, 844, theme)
            page = ctx.new_page()
            boot(page, "admin")
            page.wait_for_timeout(500)
            page.eval_on_selector("#adminCallbackSec", "el => el.scrollIntoView({block:'start'})")
            page.wait_for_timeout(350)
            snap(page, "admin_callback_390_%s" % theme)
            cid = page.evaluate("() => window.__ttokttokV60.callbacks()[0].id")
            page.eval_on_selector('[data-cb-status="contacted"][data-cb-id="%s"]' % cid, "el => el.click()")
            page.wait_for_timeout(320)
            snap(page, "admin_callback_after_390_%s" % theme)
            ctx.close()

        browser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(2)
